(function ($) {
    "use strict";

    // Spinner
    var spinner = function () {
        setTimeout(function () {
            if ($('#spinner').length > 0) {
                $('#spinner').removeClass('show');
            }
        }, 1);
    };
    spinner();

    // Back to top button
    $(window).scroll(function () {
        if ($(this).scrollTop() > 300) {
            $('.back-to-top').fadeIn('slow');
        } else {
            $('.back-to-top').fadeOut('slow');
        }
    });

    $('.back-to-top').click(function () {
        $('html, body').animate({scrollTop: 0}, 1500, 'easeInOutExpo');
        return false;
    });

    // Sidebar Toggler
    $('.sidebar-toggler').click(function () {
        $('.sidebar, .content').toggleClass("open");
        return false;
    });

    // Table row hover effect enhancement
    $('.table tbody tr').hover(
        function() {
            $(this).css('cursor', 'pointer');
        }
    );

    // Status badge color assignment (if not using Django template logic)
    $('.table tbody tr').each(function() {
        var statusCell = $(this).find('td:nth-child(4)');
        var statusText = statusCell.text().trim().toLowerCase();

        if (statusText === 'pending') {
            statusCell.html('<span class="badge bg-warning">' + statusCell.text() + '</span>');
        } else if (statusText === 'resolved') {
            statusCell.html('<span class="badge bg-success">' + statusCell.text() + '</span>');
        } else if (statusText === 'rejected') {
            statusCell.html('<span class="badge bg-danger">' + statusCell.text() + '</span>');
        }
    });

    // Reply button confirmation
    $('.table .btn-primary').click(function(e) {
        var complaint = $(this).closest('tr').find('td:first').text();
        var confirmMsg = 'Reply to complaint: "' + complaint.substring(0, 50) + '..."?';

        if (!confirm(confirmMsg)) {
            e.preventDefault();
        }
    });

    // Add tooltip for truncated complaint text
    $('.table td:first-child').each(function() {
        var $this = $(this);
        if (this.offsetWidth < this.scrollWidth) {
            $this.attr('title', $this.text());
        }
    });

})(jQuery);