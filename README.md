# 3D Cellular website

Static copy of https://3d-cellular.com, ready for Firebase Hosting.

- `deploy/` holds the site (HTML, CSS, JS, images, fonts).
- `firebase.json` points Firebase Hosting at `deploy/` and turns on clean URLs.

## Deploy

    npm install -g firebase-tools
    firebase login
    firebase use d-cellular-site
    firebase deploy --only hosting

## Notes

- The search box was removed because it needed a server.
- The contact and careers forms still post to the live site, so they do not work from this copy.
