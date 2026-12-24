/*
    Which apps the All apps popup shows for what was typed, which of them is
    the best answer, and the letter an app stands under in the start menu's
    list. Kept apart from the drawing so that it can be tried without
    a desktop (tests/taskbar).
*/
.pragma library

// Lower case and without tone marks, so that what is typed on a plain
// keyboard finds a name written with them: "tep" finds "Tệp".
function plain(text) {
    return String(text ?? "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d");
}

function startsAWord(text, wanted) {
    return text.split(/\s+/).some(word => word.startsWith(wanted));
}

// How well an app answers what was typed: 0 is best, -1 is not at all.
// "wanted" is what was typed, already through plain().
//   0  its name starts with it             "sys" and "System Monitor"
//   1  a word of its name starts with it   "mon" and "System Monitor"
//   2  it is somewhere in its name         "office" and "LibreOffice"
//   3  its kind, or a word of its kind, starts with it
//                                          "brow" and a "Web Browser"
// The kind is not searched any deeper: "ca" must not find everything that
// is an "application".
function rank(wanted, name, kind) {
    if (wanted === "") {
        return 0;
    }
    const called = plain(name);
    if (called.startsWith(wanted)) {
        return 0;
    }
    if (startsAWord(called, wanted)) {
        return 1;
    }
    if (called.includes(wanted)) {
        return 2;
    }
    const words = plain(kind);
    return words.startsWith(wanted) || startsAWord(words, wanted) ? 3 : -1;
}

function matches(wanted, name, kind) {
    return rank(wanted, name, kind) >= 0;
}

// The heading an app's name stands under in a list by letter: its first
// letter without marks ("Ảnh" under A, "Điện thoại" under D), and "#" for a
// name that starts with a digit or a sign.
function letter(name) {
    const first = plain(name).trim().charAt(0).toUpperCase();
    return first === "" || first.toLowerCase() === first ? "#" : first;
}

// One way to write an app's id. The list of all apps and the pinned apps say
// "applications:org.kde.dolphin.desktop", the list of used apps leaves the
// first part out.
function appId(id) {
    const text = String(id ?? "");
    return text.endsWith(".desktop") && !text.includes(":") ? "applications:" + text : text;
}
