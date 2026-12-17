/**
 * 3D Cellular website forms: backend (Google Apps Script web app).
 *
 * Receives the contact form and the careers form from the static site,
 * emails them to the recipient below, keeps CV files in a Drive folder and
 * logs every submission in a Google Sheet.
 *
 * Deploy as: Web app, Execute as "Me", Who has access "Anyone".
 */

var TO_EMAIL = 'jeff.sajedi@3d-cellular.com';
var SENDER_NAME = '3D Cellular website';
var FOLDER_NAME = '3D Cellular website - CV uploads';
var SHEET_NAME = '3D Cellular website - form submissions';

var MAX_FILE_BYTES = 5 * 1024 * 1024;
var ALLOWED_EXT = ['pdf', 'doc', 'docx', 'rtf', 'txt', 'odt'];
var MAX_PER_HOUR = 40;

function doGet() {
  return json_({ ok: true, service: '3D Cellular website forms' });
}

function doPost(e) {
  try {
    var data = JSON.parse(e.postData.contents);

    // Spam checks: hidden field must be empty and the form must have been open a few seconds.
    if (data.website) { return json_({ ok: true }); }
    var opened = Number(data.opened || 0);
    if (!opened || Date.now() - opened < 3000) { return json_({ ok: false, error: 'too_fast' }); }
    if (!underRateLimit_()) { return json_({ ok: false, error: 'busy' }); }

    if (data.type === 'contact') { return handleContact_(data); }
    if (data.type === 'careers') { return handleCareers_(data); }
    return json_({ ok: false, error: 'bad_request' });
  } catch (err) {
    console.error(err);
    return json_({ ok: false, error: 'server' });
  }
}

function handleContact_(d) {
  var f = {
    subject: clean_(d.subject, 150),
    name: clean_(d.name, 120),
    email: clean_(d.email, 160),
    phone: clean_(d.phone, 40),
    company: clean_(d.company, 160),
    message: clean_(d.message, 5000),
    language: d.language === 'fr' ? 'French' : 'English',
    page: clean_(d.page, 200)
  };
  if (!f.name || !validEmail_(f.email) || !f.message) { return json_({ ok: false, error: 'invalid' }); }

  var lines = [
    ['Subject', f.subject], ['Name', f.name], ['Email', f.email], ['Phone', f.phone],
    ['Company', f.company], ['Site language', f.language], ['Message', f.message]
  ];
  MailApp.sendEmail({
    to: TO_EMAIL,
    replyTo: f.email,
    name: SENDER_NAME,
    subject: '[Website contact] ' + (f.subject || 'Message') + ' - ' + f.name,
    body: plain_(lines),
    htmlBody: html_('New message from the website contact form', lines)
  });
  log_('Contact', [f.subject, f.name, f.email, f.phone, f.company, f.message, f.language, '']);
  return json_({ ok: true });
}

function handleCareers_(d) {
  var f = {
    name: clean_(d.name, 120),
    email: clean_(d.email, 160),
    position: clean_(d.position, 120),
    cover: clean_(d.cover_letter, 6000),
    language: d.language === 'fr' ? 'French' : 'English'
  };
  if (!f.name || !validEmail_(f.email) || !f.position || !f.cover) { return json_({ ok: false, error: 'invalid' }); }

  var fileName = clean_(d.resume_name, 120).replace(/[\\\/:*?"<>|]+/g, '_');
  var ext = (fileName.split('.').pop() || '').toLowerCase();
  if (!d.resume_data || !fileName || ALLOWED_EXT.indexOf(ext) < 0) { return json_({ ok: false, error: 'file_type' }); }

  var bytes = Utilities.base64Decode(d.resume_data);
  if (bytes.length > MAX_FILE_BYTES) { return json_({ ok: false, error: 'file_size' }); }

  var stamp = Utilities.formatDate(new Date(), 'UTC', 'yyyy-MM-dd HHmm');
  var blob = Utilities.newBlob(bytes, d.resume_type || 'application/octet-stream', f.name + ' - ' + fileName);
  var saved = folder_().createFile(blob.setName(stamp + ' - ' + f.name + ' - ' + fileName));

  var lines = [
    ['Position', f.position], ['Name', f.name], ['Email', f.email], ['Site language', f.language],
    ['Cover letter', f.cover], ['Resume file in Drive', saved.getUrl()]
  ];
  MailApp.sendEmail({
    to: TO_EMAIL,
    replyTo: f.email,
    name: SENDER_NAME,
    subject: '[Website application] ' + f.position + ' - ' + f.name,
    body: plain_(lines),
    htmlBody: html_('New job application from the website', lines),
    attachments: [saved.getBlob()]
  });
  log_('Careers', [f.position, f.name, f.email, '', '', f.cover, f.language, saved.getUrl()]);
  return json_({ ok: true });
}

/* ---------- helpers ---------- */

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function clean_(v, max) {
  return String(v == null ? '' : v).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '').trim().substr(0, max);
}

function validEmail_(s) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(s);
}

function esc_(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function plain_(lines) {
  return lines.filter(function (l) { return l[1]; }).map(function (l) { return l[0] + ': ' + l[1]; }).join('\n\n');
}

function html_(title, lines) {
  var rows = lines.filter(function (l) { return l[1]; }).map(function (l) {
    var val = /^https?:\/\//.test(l[1]) ? '<a href="' + esc_(l[1]) + '">' + esc_(l[1]) + '</a>' : esc_(l[1]).replace(/\n/g, '<br>');
    return '<tr><td style="padding:6px 12px 6px 0;vertical-align:top;color:#555"><b>' + esc_(l[0]) + '</b></td><td style="padding:6px 0">' + val + '</td></tr>';
  }).join('');
  return '<div style="font-family:Arial,sans-serif;font-size:14px"><h3>' + esc_(title) + '</h3><table>' + rows + '</table></div>';
}

function underRateLimit_() {
  var cache = CacheService.getScriptCache();
  var key = 'hour_' + Utilities.formatDate(new Date(), 'UTC', 'yyyyMMddHH');
  var n = Number(cache.get(key) || 0) + 1;
  cache.put(key, String(n), 3700);
  return n <= MAX_PER_HOUR;
}

function folder_() {
  var props = PropertiesService.getScriptProperties();
  var id = props.getProperty('folderId');
  if (id) { try { return DriveApp.getFolderById(id); } catch (e) { /* recreate below */ } }
  var folder = DriveApp.createFolder(FOLDER_NAME);
  props.setProperty('folderId', folder.getId());
  return folder;
}

function sheet_() {
  var props = PropertiesService.getScriptProperties();
  var id = props.getProperty('sheetId');
  var ss;
  if (id) { try { ss = SpreadsheetApp.openById(id); } catch (e) { ss = null; } }
  if (!ss) {
    ss = SpreadsheetApp.create(SHEET_NAME);
    ss.getSheets()[0].appendRow(['Time (UTC)', 'Form', 'Subject / position', 'Name', 'Email', 'Phone', 'Company', 'Message / cover letter', 'Language', 'Resume file']);
    props.setProperty('sheetId', ss.getId());
  }
  return ss.getSheets()[0];
}

function log_(form, v) {
  try {
    sheet_().appendRow([new Date(), form, v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7]]);
  } catch (e) {
    console.error('log failed', e);
  }
}

/** Run once from the editor to grant permissions (sends no email). */
function authorize() {
  folder_();
  sheet_();
  MailApp.getRemainingDailyQuota();
}
