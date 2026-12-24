// A stand-in for the part of Plasma's desktop scripting that NozaOS's taskbar
// scripts use: panels, their widgets, a widget's place and its settings.
// test_taskbar.py puts this in front of the script it tries.
//
// It keeps to what the real thing does where the scripts depend on it:
//   - a list written as a setting is kept as text with commas, and read
//     back as that text;
//   - a setting never written reads as the default handed to readConfig();
//   - a widget given a place is taken out first, then put in at that place,
//     never past the last one (Plasma's Widget::setIndex).

function makeDesktop(start) {
    var nextId = 1
    var desktop = { panels: [] }

    function makeWidget(panel, type) {
        var groups = {}
        var group = ""
        var widget = { id: nextId++, type: type, removed: false, reloads: 0, globalShortcut: "", settings: groups }
        Object.defineProperty(widget, "currentConfigGroup", {
            get: function () { return group.split("/") },
            set: function (names) { group = names.join("/") }
        })
        widget.readConfig = function (key, otherwise) {
            var settings = groups[group] || {}
            return key in settings ? settings[key] : otherwise
        }
        widget.writeConfig = function (key, value) {
            groups[group] = groups[group] || {}
            groups[group][key] = Array.isArray(value) ? value.join(",") : String(value)
        }
        widget.reloadConfig = function () { widget.reloads++ }
        widget.remove = function () {
            widget.removed = true
            panel.order = panel.order.filter(function (id) { return id !== widget.id })
        }
        Object.defineProperty(widget, "index", {
            get: function () { return panel.order.indexOf(widget.id) },
            set: function (place) {
                var order = panel.order.filter(function (id) { return id !== widget.id })
                order.splice(Math.min(Math.max(0, place), order.length - 1), 0, widget.id)
                panel.order = order
            }
        })
        return widget
    }

    function makePanel() {
        // "all" is every widget in the order it was made, which is the order
        // widgets() answers in; "order" is the ids from left to right.
        var panel = { all: [], order: [] }
        panel.addWidget = function (type) {
            var widget = makeWidget(panel, type)
            panel.all.push(widget)
            panel.order.push(widget.id)
            return widget
        }
        panel.widgets = function (type) {
            return panel.all.filter(function (widget) {
                return !widget.removed && (type === undefined || widget.type === type)
            })
        }
        panel.widgetById = function (id) {
            return panel.all.filter(function (widget) { return widget.id === id })[0]
        }
        Object.defineProperty(panel, "widgetIds", {
            get: function () { return panel.widgets().map(function (widget) { return widget.id }) }
        })
        desktop.panels.push(panel)
        return panel
    }
    desktop.newPanel = makePanel

    // What the test starts from: [{ widgets: [{ type, settings: { group: { key: text } } }] }]
    start.forEach(function (given) {
        var panel = makePanel()
        given.widgets.forEach(function (one) {
            var widget = panel.addWidget(one.type)
            Object.keys(one.settings || {}).forEach(function (name) {
                widget.currentConfigGroup = name.split("/")
                Object.keys(one.settings[name]).forEach(function (key) {
                    widget.writeConfig(key, one.settings[name][key])
                })
            })
            widget.currentConfigGroup = []
        })
    })

    // What the test looks at afterwards.
    desktop.describe = function () {
        return desktop.panels.map(function (panel) {
            var byId = {}
            panel.widgets().forEach(function (widget) { byId[widget.id] = widget })
            return {
                order: panel.order.map(function (id) { return byId[id].type }),
                settings: panel.order.map(function (id) { return byId[id].settings }),
                reloads: panel.order.map(function (id) { return byId[id].reloads })
            }
        })
    }
    return desktop
}
