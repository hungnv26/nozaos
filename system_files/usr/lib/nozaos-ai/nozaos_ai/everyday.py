"""What people call an app, when it is not what the app calls itself.

Somebody who comes from Windows asks for "Word" or "the browser". The apps
here are called LibreOffice Writer and Firefox, and the assistant said that no
such app was installed. Only words that mean a kind of app are here. The name
of one certain program that is not on the PC ("Chrome") finds nothing, so that
the assistant can offer to install it.
"""

import re
import unicodedata

# What people say, and the kind of file or address whose usual app they mean.
BY_KIND = {
    "x-scheme-handler/https": ("browser", "web browser", "internet browser", "internet", "web", "trình duyệt", "trình duyệt web", "duyệt web", "mạng"),
    "x-scheme-handler/mailto": ("email", "e mail", "mail", "mail app", "outlook", "thư", "thư điện tử", "hộp thư"),
    "audio/mpeg": ("music", "music player", "nhạc", "nghe nhạc", "trình phát nhạc", "trình nghe nhạc"),
    "video/mp4": ("video", "videos", "video player", "movies", "media player", "windows media player", "phim", "xem phim", "xem video", "trình phát video"),
    "image/png": ("photos", "pictures", "photo viewer", "picture viewer", "image viewer", "ảnh", "xem ảnh", "trình xem ảnh"),
    "application/pdf": ("pdf", "pdf reader", "pdf viewer", "adobe reader", "acrobat reader", "trình đọc pdf", "đọc pdf"),
}

# What people say, and the app NozaOS has for it.
BY_APP = {
    "org.libreoffice.LibreOffice.writer": ("word", "word processor", "writer", "soạn thảo", "soạn thảo văn bản", "trình soạn thảo văn bản"),
    "org.libreoffice.LibreOffice.calc": ("excel", "spreadsheet", "spreadsheets", "calc", "bảng tính"),
    "org.libreoffice.LibreOffice.impress": ("powerpoint", "power point", "presentation", "presentations", "slides", "impress", "trình chiếu", "bài thuyết trình"),
    "org.libreoffice.LibreOffice.base": ("access", "database", "cơ sở dữ liệu"),
    "org.libreoffice.LibreOffice": ("office", "bộ văn phòng", "văn phòng"),
    "org.kde.kwrite": ("notepad", "wordpad", "text editor", "notes", "ghi chú", "sổ ghi chú"),
    "org.kde.dolphin": ("explorer", "file explorer", "windows explorer", "file manager", "my files", "folders", "tệp", "tập tin", "thư mục", "quản lý tệp", "trình quản lý tệp"),
    "nozaos-this-pc": ("my computer", "my pc", "this computer", "computer", "máy tính của tôi", "máy tính này"),
    "org.kde.kcalc": ("calculator", "máy tính bỏ túi", "máy tính cầm tay"),
    "org.kde.kolourpaint": ("mspaint", "drawing", "vẽ", "vẽ tranh"),
    "org.kde.spectacle": ("snip", "snipping tool", "snip and sketch", "screen capture", "chụp màn hình", "công cụ cắt"),
    "org.kde.plasma-systemmonitor": ("taskmgr", "system monitor", "activity monitor", "quản lý tác vụ", "trình quản lý tác vụ"),
    "org.kde.konsole": ("command prompt", "cmd", "powershell", "command line", "console", "dòng lệnh", "cửa sổ lệnh"),
    "systemsettings": ("control panel", "system settings", "cài đặt", "bảng điều khiển"),
    "org.kde.discover": ("app store", "software store", "software center", "cửa hàng", "cửa hàng ứng dụng", "kho ứng dụng"),
    "org.kde.ark": ("zip", "winzip", "winrar", "7zip", "7 zip", "archive", "giải nén", "nén tệp"),
    "org.kde.partitionmanager": ("disk management", "disk manager", "quản lý ổ đĩa"),
    "org.kde.kcharselect": ("charmap", "bảng ký tự"),
    "org.kde.plasma.camera": ("webcam", "máy ảnh"),
    "org.kde.krdc": ("remote desktop connection", "mstsc", "điều khiển từ xa"),
    "org.kde.kdeconnect.app": ("phone link", "your phone", "điện thoại"),
    "org.kde.skanpage": ("scanner", "máy quét", "quét tài liệu"),
}

_AROUND = re.compile(r"^(the|my|a|an|app|ứng dụng|phần mềm|chương trình|microsoft|ms|windows)\s+|\s+(app|application|program)$")


def plain(words):
    """Small letters, one space between words, no dots and dashes."""
    words = unicodedata.normalize("NFC", words).lower()
    return " ".join(re.sub(r"[-_.,!?\"'“”]+", " ", words).split())


def ways(words):
    """What was said, then what is left of it without "the ... app"."""
    said = plain(words)
    found = [said]
    while True:
        shorter = _AROUND.sub("", said).strip()
        if not shorter or shorter == said:
            return found
        said = shorter
        found.append(said)


def kind_of(words):
    """The kind of file whose usual app is meant, or ""."""
    return next((kind for kind, names in BY_KIND.items() if words in names), "")


def app_of(words):
    """The .desktop file of the app that is meant, or ""."""
    return next((app + ".desktop" for app, names in BY_APP.items() if words in names), "")
