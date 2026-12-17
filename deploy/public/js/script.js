(function($) {

    $('[data-toggle="offcanvas"]').on('click', function() {
        $('.navbar-collapse').toggleClass('show');
    });

    /*==== Nav ====*/
    $('.navbar-collapse a').on('click', function() {
        $(".navbar-collapse").collapse('hide');
    });
    
    /*==== Nav ====*/
    $('.fa-caret-down').on("click", function(e) {
        e.preventDefault();
        $(this).next().slideToggle('');
    });

})(jQuery);