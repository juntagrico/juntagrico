/**
 * SearchBuilder compares numbers wrongly, if the decimal symbol isn't a point, e.g. 87,5% is read as 875.
 * This makes all its number conditions accept decimal comma and point, in the table and in the search input.
 * Can be removed once this is fixed: https://github.com/DataTables/SearchBuilder/issues/30
 */
function fix_search_builder_decimals(criteria_class) {
    // Remove units and all but the last separator. Then use point as decimal symbol. Empty values stay empty.
    const normalize = (value) => typeof value === 'string'
        ? value.replace(/[^0-9.,-]/g, '').replace(/[.,](?=.*[.,])/g, '').replace(',', '.')
        : value
    for (const conditions of [criteria_class.numConditions, criteria_class.numFmtConditions]) {
        for (const condition of Object.values(conditions)) {
            const search = condition.search
            condition.search = (value, input, criteria) => search(
                normalize(value), input.map(normalize), Object.create(criteria, {parseNumber: {value: Number}})
            )
        }
    }
}

// Datatables
$(function () {
    if ($.fn.dataTable) {
        if ($.fn.dataTable.Buttons) {
            // Show buttons separately (with gap) instead of a joined bootstrap btn-group.
            $.fn.dataTable.Buttons.defaults.dom.container.className = 'dt-buttons d-flex flex-wrap gap-1 justify-content-center justify-content-md-start'
        }
        if ($.fn.dataTable.Criteria) {
            fix_search_builder_decimals($.fn.dataTable.Criteria)
        }
        $.extend($.fn.dataTable.defaults, {
            responsive: true,
            paging: false,
            info: false,
            ordering: false,
            search: {
                smart: false,
                regex: true
            },
            searchBuilder: {
                columns: ".search-builder-column"
            },
            language: dt_language,
            layout: {
                topStart: {
                    // Add class here to make row sticky. Keep default layout.
                    rowClass: 'row justify-content-between table-sticky-row',
                    features: ['pageLength']
                },
                topEnd: 'search',
                bottomStart: 'info',
                bottomEnd: 'paging'
            },
            initComplete: function (settings) {
                let api = new $.fn.dataTable.Api(settings)
                // activate column search inputs
                if (api.init().searching !== false) {
                    $("th.filter:not(:has(> input))", this).each(function () {
                        $(this).append("<input type='text' placeholder='' class='form-control form-control-sm' />");
                    });
                }
                this.api().columns().every(function () {
                    let that = this;
                    $("input", this.header()).on("keyup change", function () {
                        if (that.search() !== this.value) {
                            that.search(this.value, true, false).draw();
                        }
                    }).on("click", function (e) {
                        e.preventDefault();
                        e.stopPropagation();
                    });
                });
            }
        });
    }

    $('.swapper').Swap()
    $('.account-search-launcher').on('input', function (e) {
        let modal = $('#account_search_modal')
        modal.modal('show')
        let launcher = $(this);
        $('#account_search_modal .select2-search__field').val(launcher.val())
        launcher.val('')
    })
});

function email_button(action, default_email_all) {
    return {
        text: '<i class="bi bi-envelope"></i> ' + email_button_string[0],
        init: function (dt, node, config) {
            let that = this;
            dt.on('draw select.dt.DT deselect.dt.DT', function () {
                const count = get_email_ids(get_selected_or_all(dt)).size
                that.enable(count > 0)
                that.text(
                    '<i class="bi bi-envelope"></i> ' +
                    email_button_string[Math.min(2, count)].replace("{count}", count)
                )
            })
        },
        action: function (e, dt, node, config) {
            let email_ids = get_email_ids(get_selected_or_all(dt))
            let method = 'GET'
            let data = null
            // shortcut if all or no rows are selected, send no data, if form defaults to all recipients
            if (!(default_email_all && email_ids.size === get_email_ids(dt.rows().nodes()).size)) {
                data = {
                    members: compressIntArray(Array.from(email_ids)),
                }
                if (action.length + 9 + data.members.length > 4000) {
                    // prevent 414 error
                    method = 'POST'
                }
            }
            send_form(action, '', data, method)
        }
    }
}

function timed_text_class_change(button, dt, node, new_text, new_class, duration) {
    if (!node.is('.' + new_class)) { // catch double click
        node.addClass(new_class)
        button.text(new_text)
        window.setTimeout(function () {
            dt.trigger('draw')  // resets button text
            node.removeClass(new_class)
        }, duration || 3000)
    }
}

function with_count(text, count) {
    // show the number of affected entries, so it is clear on how many entries the button acts
    return text + '<span class="badge-pill badge-dark ml-2">' + count + '</span>'
}

function email_copy_button() {
    let text = '<i class="bi bi-clipboard"></i> ' + email_copy_string
    let copied_text = '<i class="bi bi-check"></i> ' + email_copied_string
    return {
        text: text,
        init: function (dt, node, config) {
            let that = this;
            dt.on('draw select.dt.DT deselect.dt.DT', function () {
                const count = get_emails(dt).size
                that.enable(count > 0)
                that.text(with_count(text, count))
            })
        },
        action: function (e, dt, node, config) {
            timed_text_class_change(this, dt, node, copied_text, 'btn-success')
            let emails = get_emails(dt)
            navigator.clipboard.writeText(Array.from(emails).join("\n"))
        }
    }
}

function id_action_button(text, action, csrf_token, selector, field='ids', confirm=null) {
    return {
        text: text,
        init: function (dt, node, config) {
            let that = this;
            dt.on('draw select.dt.DT deselect.dt.DT', function () {
                const count = fetch_unique_from_table(get_selected_or_all(dt), selector).size
                that.enable(count > 0)
                that.text(with_count(text, count))
            })
            that.disable()
        },
        action: function (e, dt, node, config) {
            let elements = fetch_unique_from_table(get_selected_or_all(dt), selector)
            if (confirm) {
                let confirm_text = confirm[Math.min(2, elements.size)-1].replace('{count}', elements.size)
                if (!window.confirm(confirm_text)) return
            }
            send_form(action, csrf_token, {
                [field]: Array.from(elements).join("_"),
            })
        }
    }
}

function get_email_ids(dt) {
    return new  Set($('.email', dt).map(function () {
        return $(this).data('id')
    }).get())
}

function get_emails(dt) {
    return fetch_unique_from_table(get_selected_or_all(dt), '.email')
}

function fetch_unique_from_table(node, selector) {
    // split each node text separately, so that entries of adjacent nodes can not merge
    let entries = $(selector, node).map(function () {
        return $(this).text().trim().split(/[\s,]+/)
    }).get()
    return new Set(entries.filter(entry => entry !== ''))
}

function get_selected_or_all(dt) {
    let selected = dt.rows(':visible', {selected: true, search: 'applied'})
    return selected.any() ? selected.nodes() : dt.rows(':visible', {search: 'applied'}).nodes()
}

function send_form(action, csrf_token, data, method='POST') {
    let form = $('<form action="' + action + '" method="' + method + '">' + csrf_token + '</form>')
    for (const key in data) {
        form.append($('<input type="hidden" name="' + key + '" value="' + data[key] + '"/>'))
    }
    $('body').append(form)
    form.submit()
}


$.fn.EmailButton = function (tables, selector = '.email') {
    tables = Array.isArray(tables) ? tables : [tables]
    let form = $(this)

    let fetch_emails = function () {
        let email_ids = new Set()
        for (let table of tables) {
            email_ids = new Set([...email_ids, ...get_email_ids(get_selected_or_all(table))])
        }
        return email_ids
    }

    // Move the button (and the corresponding form) to the same level as the filter input
    if (tables.length === 1)
        form.appendTo($(".row:first-child > div:first-child", $(tables[0].table().node()).parent().parent().parent()))
    // On submit collect emails from table and first.
    form.submit(function (event) {
        let emails = fetch_emails()
        $("[name='members']", this).val(Array.from(emails).join("-"))
    })

    // update counter in email button when table if filtered
    for (let table of tables) {
        table.on('draw', function () {
            const count = fetch_emails().size
            let button = $("[type='submit']", form)
            button.prop("disabled", count === 0)
            button.text(email_button_string[Math.min(2, count)].replace("{count}", count))
        }).draw()
    }
    return this;
};


// Form Elements

$.fn.ToggleButton = function (selector, callback) {
    $(this).each(function() {
        let button = $(this)
        let this_selector = selector || button.data('filter')
        // initialize correct value after reload
        let is_checked = button.is(':checked')
        $(this_selector).toggle(is_checked);
        if (callback) {
            callback(button, this_selector, is_checked)
        }
        // change on click
        button.change(function () {
            $(this_selector).toggle(this.checked);
            if (callback) {
                callback(button, this_selector, this.checked)
            }
        });
    })
}

$.fn.AjaxSlider = function (activate_url, disable_url, placeholder = '{value}', csrf_token = '') {
    $(this).change(function () {
        let slider = $(this)
        let data = {csrfmiddlewaretoken: csrf_token}
        if (slider.is(':checked')) {
            $.post(activate_url.replace(placeholder, slider.val()), data);
        } else {
            $.post(disable_url.replace(placeholder, slider.val()), data);
        }
    })
}


$.fn.Swap = function (target) {
    $(this).on("click", function (e) {
        $($.find(target || $(this).data('swap'))).toggleClass("d-none");
        e.preventDefault();
        return false;
    })
}


// Maps

function default_tile_layer() {
    return L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
    {
        referrerPolicy: 'strict-origin-when-cross-origin',
        attribution: 'Map data &copy; <a href="https://www.openstreetmap.org/">OpenStreetMap</a> contributors, ' +
            '<a href="https://creativecommons.org/licenses/by-sa/2.0/">CC-BY-SA</a>'
    })
}

function map_with_markers(locations, selected) {
    let markers = new Map();
    let map = null;
    let positions = locations.filter((location) => location.latitude && location.longitude);
    if (positions.length > 0) {
        $('#map-container').append('<div id="location-map">')
        map = L.map('location-map');
        default_tile_layer().addTo(map);

        $.each(positions, function (i, position) {
            let marker = add_marker(position, map)
            if (marker) {
                let index = position.id || i
                markers.set(index, marker)
            }
        });
        if (markers.size > 0) {
            let group = new L.featureGroup(Array.from(markers.values()));
            map.fitBounds(group.getBounds(), {padding: [100, 100]});
        }
        if (markers.get(selected)) {
            markers.get(selected).openPopup()
        }
    }
    return [map, markers]
}

function add_marker(location, map) {
    if (location.latitude && location.longitude) {
        let marker = L.marker([location.latitude, location.longitude]).addTo(map);
        let description = "<strong>" + location.name + "</strong><br/>"
        if (location.addr_street) description += location.addr_street + "<br/>"
        if (location.addr_zipcode) description += location.addr_zipcode + " "
        if (location.addr_location) description += location.addr_location
        marker.bindPopup(description);
        marker.name = location.name
        return marker
    }
}

function toggle_depot_description(selection) {
    // display description of selected depot
    let selected = selection.value || selection.val()
    $('#depot-description-container').children().hide()
    $('#depot-description-container-'+selected).show()
}

function init_depot_map(map, markers) {
    let depot_selector = $('#depot')
    depot_selector.on('change', function(e){
        let selected = parseInt(this.value) || this.val()
        if (map) map.closePopup()
        let marker = markers.get(selected)
        if (marker !== undefined) marker.openPopup()
        toggle_depot_description(this)
    })
    // set selected when clicking on marker
    for (let [id, marker] of markers ) {
        marker.on('click', function(e) {
            depot_selector.val(id).change()
        })
    }
    // initialize
    toggle_depot_description(depot_selector)
}

function sliceCommon(base, value) {
    // compute longest common prefix of strings and return only reminder
    let p = 0;
    const Ls = base.length, Le = value.length;
    while (p < Ls && p < Le && base[p] === value[p]) p++;
    return value.slice(p) || '0';
}

function compressIntArray(input) {
    /* convert array of integers into compact string representation:
    E.g. [1,2,3,13,15]  -> '1-3_13_5'
    */
    if (!input || input.length === 0) return '';
    // sort and convert to bigint
    const values = input.map(x => BigInt(x)).sort((x, y) => (x < y ? -1 : x > y ? 1 : 0));
    const out = [];
    let last = ''
    let i = 0;
    while (i < values.length) {
        // build compact string
        let k = i;
        while (k + 1 < values.length && values[k + 1] === values[k] + 1n) k++;
        if (k === i ) {
            const value = values[i].toString()
            out.push(sliceCommon(last, value));
            last = value
        } else {
            const start = values[i].toString();
            const end = values[k].toString();
            out.push(sliceCommon(last, start) + '-' + sliceCommon(start, end));
            last = end
        }
        i = k + 1;
    }
    return out.join('_')
}
