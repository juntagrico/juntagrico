$(function () {
    // if all with active subcription are selected, selection of depots and subscription categories is obsolete
    $('[value="all_subscriptions"]').on('change', function () {
        $('#div_id_to_depots, #div_id_to_categories').toggle(!this.checked)
    })

    // if all are selected, all other selections are obsolete
    $('[value="all"]').on('change', function () {
        let parent = $(this).parent()
        parent.siblings().toggle(!this.checked)
        parent.parent().parent().siblings('div').toggle(!this.checked)
    })

    // update the number of recipients in the submit button
    $('#fieldset_to').on('change', function () {
        let submit_button = $('#submit-id-submit')
        const url = submit_button.data('countUrl')
        const data = $('#fieldset_to').serialize()
        $.ajax({
            type: url.length + data.length < 4000 ? 'GET' : 'POST',
            url: url,
            data: data,
            success: function (text) {
                $('#submit-id-submit').val(text)
            },
        });
    }).trigger('change')
})
