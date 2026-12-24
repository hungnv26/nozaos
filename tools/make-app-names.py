#!/usr/bin/env python3
"""Writes the files that give KDE's apps their NozaOS names inside their own
windows: "Files" in the title bar of Dolphin, "Task Manager" for System
Monitor, and "Welcome to NozaOS" in the first-boot wizard.

    python3 tools/make-app-names.py

The menu names are set in build_files/tweaks.sh. A window title is different:
the app builds it from text compiled into the program, and the only way to
change that text without rebuilding the app is the one translators use. So
this writes a small "translation" for a variant of English that exists only
on NozaOS, en@nozaos, holding nothing but the changed names. The file
etc/xdg/plasma-localerc makes that variant the first language of the desktop;
every other piece of text falls through to plain English.

Someone who picks another language in Settings gets KDE's own names in that
language, unless the language is in TRANSLATED below.

Each entry below is: the app's translation file, the text as the app has it
(with its context, if it has one), and the NozaOS text.
"""

import struct
from pathlib import Path

LANGUAGE = "en@nozaos"
OUT = Path(__file__).resolve().parent.parent / "system_files/usr/share/locale" / LANGUAGE / "LC_MESSAGES"

NAMES = {
    "dolphin": [
        (None, "Dolphin", "Files"),
    ],
    "plasma-systemmonitor": [
        (None, "System Monitor", "Task Manager"),
        ("@action", "About System Monitor", "About Task Manager"),
        ("@menu-action", "About System Monitor", "About Task Manager"),
    ],
    "systemsettings": [
        (None, "System Settings", "Settings"),
    ],
    "plasma-discover": [
        (None, "Discover", "Store"),
    ],
    "konsole": [
        (None, "Konsole", "Terminal"),
        ("@title", "Konsole", "Terminal"),
    ],
    # The sidebar of Files and of every "Open" and "Save" window.
    "kio6": [
        ("@item", "Devices", "This PC"),
        ("@item:inmenu", "Devices", "This PC"),
        ("@item", "Removable Devices", "Removable drives"),
        ("KFile System Bookmarks", "Trash", "Recycle Bin"),
    ],
    "plasma-welcome": [
        ("@title", "Welcome Center", "NozaOS Tips"),
        ("@action:inmenu", "About Welcome Center", "About NozaOS Tips"),
    ],
    "org.kde.plasmasetup": [
        (None, "Welcome to<br/><b>Plasma Desktop</b>", "Welcome to<br/><b>NozaOS</b>"),
        (None, "Make Plasma yours", "Make NozaOS yours"),
    ],
    # Settings pages, the desktop and its panels: KDE's product names that show on
    # a button, a title or in an explanation. Credits and log lines are left alone.
    "kcm_desktoptheme": [
        (
            "@info:tooltip",
            "Cannot delete system-installed Plasma styles",
            "Styles that came with the system cannot be deleted",
        ),
        ("@info:tooltip", "Cannot delete the active Plasma style", "The style in use cannot be deleted"),
        ("@info:tooltip", "Don’t delete this Plasma style", "Don’t delete this style"),
        ("@info:tooltip", "Remove Plasma style", "Remove this style"),
    ],
    "plasma_shell_org.kde.plasma.desktop": [
        (
            "@info:tooltip",
            "The current Plasma style does not support opacity options.",
            "The current desktop style does not support opacity options.",
        ),
    ],
    "kcm_kwallet": [
        (None, "Enable the KDE wallet subsystem", "Keep passwords for apps"),
        (None, "Use KWallet for Secret Service Interface", "Also for apps that use the Secret Service interface"),
    ],
    "kcm_plasmalogin": [
        (None, "Open KDE Wallet Settings", "Open Saved Passwords"),
        ("@action:button", "Apply Plasma Settings…", "Apply Desktop Settings…"),
        ("@title:window", "Apply Plasma Settings", "Apply Desktop Settings"),
        (
            None,
            "This will make the Plasma login screen reflect your customizations to the following Plasma settings:",
            "This will make the sign-in screen follow your own choice of these settings:",
        ),
        (
            None,
            "Please note that theme and font files must be installed globally to be reflected on the Plasma login screen.",
            "Themes and fonts show on the sign-in screen only when they are installed for everyone on this PC.",
        ),
    ],
    "kcm_kwin_scripts": [
        (None, "Import KWin Script", "Import Window Script"),
        (None, "KWin Script (*.kwinscript)", "Window script (*.kwinscript)"),
        (None, "Error when uninstalling KWin Script: %1", "Error when uninstalling the window script: %1"),
    ],
    "kcm_lookandfeel": [
        (None, "Plasma Style", "Desktop Style"),
        (None, "Reset the Plasma Desktop layout", "Reset the desktop layout"),
        (
            "@info",
            "Plasma’s current appearance and theme settings will be saved in a new global theme.",
            "The current appearance and theme settings will be saved in a new global theme.",
        ),
    ],
    "kcm_notifications": [
        (
            None,
            "Notifications are currently not provided by Plasma.",
            "Notifications are currently not provided by the desktop.",
        ),
        (
            "Vendor and product name",
            "Notifications are currently provided by '%1 %2' instead of Plasma.",
            "Notifications are currently provided by '%1 %2' instead of the desktop.",
        ),
    ],
    "kcm_plasmasearch": [
        ("@action:button in toolbar", "Configure KRunner…", "Configure Run and Search…"),
        ("@info", "KRunner plugin installation failed", "The search plugin could not be installed"),
        (
            "@info:usagetip",
            "Enable or disable plugins (used in KRunner, Application Launcher, and the Overview effect). Mark plugins as favorites and arrange them in order you want to prioritize them.",
            "Enable or disable plugins (used in Run and Search, the start menu, and the Overview effect). Mark plugins as favorites and arrange them in order you want to prioritize them.",
        ),
    ],
    "kcm_workspace": [
        ("@title:group", "Plasma", "Desktop"),
        (
            "Part of the sentence 'Allow Plasma to show panel and widget tooltips'",
            "Allow Plasma to show:",
            "Allow the desktop to show:",
        ),
    ],
    "kcmkwinscreenedges": [
        (None, "Show KRunner", "Show Run and Search"),
    ],
    "kcm_keys": [
        ("@item:intable", "Plasma Workspace", "Desktop"),
    ],
    "kcm_krdpserver": [
        (
            None,
            "Users allowed to login, passwords are stored in KWallet",
            "People who may sign in; their passwords are kept in Saved Passwords",
        ),
    ],
    "kcm_users": [
        (None, "What is KWallet?", "What is the password store?"),
        (
            "@info",
            "Now that you have changed your login password, consider changing the password on your default KWallet to match it.",
            "Now that you have changed your login password, consider changing the password of your password store to match it.",
        ),
        (
            None,
            "KWallet is a password manager that stores your passwords for wireless networks and other encrypted resources. It is locked with its own password which differs from your login password. If the two passwords match, it can be unlocked at login automatically so you don't have to enter the KWallet password yourself.",
            "The password store keeps your passwords for wireless networks and other protected things. It is locked with its own password, which differs from your login password. If the two passwords match, it is unlocked when you sign in and you never have to type its password.",
        ),
    ],
    "kcm_cursortheme": [
        (
            None,
            "You have to restart the Plasma session for your newly applied mouse pointer theme to display correctly.",
            "Sign out and in again for the new mouse pointer to show everywhere.",
        ),
    ],
    "kcm_fonts": [
        (
            "@info:usagetip",
            "Plasma is not designed to be usable with fonts smaller than 4pt. Size has been reset to 4pt.",
            "The desktop cannot be used with fonts smaller than 4pt. Size has been reset to 4pt.",
        ),
    ],
    "kcm_baloofile": [
        (
            "@info inlinemessage",
            "This will disable file searching in KRunner and launcher menus, and remove extended metadata display from all KDE applications.",
            "This will turn off finding files from the search box and the start menu, and Files will show fewer details about them.",
        ),
    ],
    "plasma_applet_org.kde.desktopcontainment": [
        ("@option:radio Typing on the desktop activates KRunner", "Activates KRunner", "Opens Run and Search"),
    ],
    "plasma_applet_org.kde.plasma.windowlist": [
        ("@title:window title shown e.g. for desktop and expanded widgets", "Plasma Desktop", "Desktop"),
    ],
}

# The same names in other languages: the NozaOS name in English -> the name
# in that language. Written as translations/<language>/names/*.po, which the
# image build lays over KDE's own translation of that language (see
# build_files/translations.py). A language not listed here shows KDE's names.
TRANSLATED = {
    "vi": {
        "Files": "Tệp",
        "Task Manager": "Trình quản lý tác vụ",
        "About Task Manager": "Giới thiệu Trình quản lý tác vụ",
        "Settings": "Cài đặt",
        "Store": "Cửa hàng",
        "Terminal": "Terminal",
        "This PC": "Máy tính này",
        "Removable drives": "Ổ đĩa di động",
        "Recycle Bin": "Thùng rác",
        "NozaOS Tips": "Mẹo dùng NozaOS",
        "About NozaOS Tips": "Giới thiệu Mẹo dùng NozaOS",
        "Welcome to<br/><b>NozaOS</b>": "Chào mừng đến với<br/><b>NozaOS</b>",
        "Make NozaOS yours": "Biến NozaOS thành của bạn",
        "Styles that came with the system cannot be deleted": "Không thể xoá các kiểu có sẵn trong hệ thống",
        "The style in use cannot be deleted": "Không thể xoá kiểu đang dùng",
        "Don’t delete this style": "Đừng xoá kiểu này",
        "Remove this style": "Xoá kiểu này",
        "The current desktop style does not support opacity options.": "Kiểu bàn làm việc hiện tại không hỗ trợ các lựa chọn độ mờ đục.",
        "Keep passwords for apps": "Giữ mật khẩu cho các ứng dụng",
        "Also for apps that use the Secret Service interface": "Cả cho các ứng dụng dùng giao diện Secret Service",
        "Open Saved Passwords": "Mở Mật khẩu đã lưu",
        "Apply Desktop Settings…": "Áp dụng thiết lập bàn làm việc…",
        "Apply Desktop Settings": "Áp dụng thiết lập bàn làm việc",
        "This will make the sign-in screen follow your own choice of these settings:": "Việc này sẽ làm cho màn hình đăng nhập theo các thiết lập sau của bạn:",
        "Themes and fonts show on the sign-in screen only when they are installed for everyone on this PC.": "Chủ đề và phông chữ chỉ hiện trên màn hình đăng nhập khi được cài cho mọi người dùng của máy tính này.",
        "Import Window Script": "Nhập kịch bản cửa sổ",
        "Window script (*.kwinscript)": "Kịch bản cửa sổ (*.kwinscript)",
        "Error when uninstalling the window script: %1": "Lỗi khi gỡ cài đặt kịch bản cửa sổ: %1",
        "Desktop Style": "Kiểu bàn làm việc",
        "Reset the desktop layout": "Đặt lại bố cục bàn làm việc",
        "The current appearance and theme settings will be saved in a new global theme.": "Các thiết lập diện mạo và chủ đề hiện tại sẽ được lưu vào một chủ đề toàn cục mới.",
        "Notifications are currently not provided by the desktop.": "Thông báo hiện không do bàn làm việc cung cấp.",
        "Notifications are currently provided by '%1 %2' instead of the desktop.": "Thông báo hiện do '%1 %2' cung cấp thay cho bàn làm việc.",
        "Configure Run and Search…": "Cấu hình Chạy và tìm kiếm…",
        "The search plugin could not be installed": "Không cài đặt được phần cài cắm tìm kiếm",
        "Enable or disable plugins (used in Run and Search, the start menu, and the Overview effect). Mark plugins as favorites and arrange them in order you want to prioritize them.": "Bật hoặc tắt các phần cài cắm (dùng trong Chạy và tìm kiếm, menu Bắt đầu và hiệu ứng Tổng quan). Đánh dấu các phần cài cắm là ưa thích và sắp xếp chúng theo thứ tự ưu tiên bạn muốn.",
        "Desktop": "Bàn làm việc",
        "Allow the desktop to show:": "Cho phép bàn làm việc hiện:",
        "Show Run and Search": "Hiện Chạy và tìm kiếm",
        "People who may sign in; their passwords are kept in Saved Passwords": "Những người được phép đăng nhập; mật khẩu của họ nằm trong Mật khẩu đã lưu",
        "What is the password store?": "Kho mật khẩu là gì?",
        "Now that you have changed your login password, consider changing the password of your password store to match it.": "Bạn vừa đổi mật khẩu đăng nhập, hãy cân nhắc đổi mật khẩu của kho mật khẩu cho khớp.",
        "The password store keeps your passwords for wireless networks and other protected things. It is locked with its own password, which differs from your login password. If the two passwords match, it is unlocked when you sign in and you never have to type its password.": "Kho mật khẩu giữ các mật khẩu cho mạng không dây và những thứ được bảo vệ khác. Nó được khoá bằng mật khẩu riêng, khác với mật khẩu đăng nhập của bạn. Nếu hai mật khẩu khớp nhau, nó được mở khoá khi bạn đăng nhập và bạn không phải nhập mật khẩu của nó.",
        "Sign out and in again for the new mouse pointer to show everywhere.": "Hãy đăng xuất rồi đăng nhập lại để con trỏ chuột mới hiện ở mọi nơi.",
        "The desktop cannot be used with fonts smaller than 4pt. Size has been reset to 4pt.": "Không thể dùng bàn làm việc với phông chữ nhỏ hơn 4pt. Cỡ chữ đã được đặt lại thành 4pt.",
        "This will turn off finding files from the search box and the start menu, and Files will show fewer details about them.": "Việc này sẽ tắt việc tìm tệp từ ô tìm kiếm và menu Bắt đầu, và ứng dụng Tệp sẽ hiện ít chi tiết hơn về chúng.",
        "Opens Run and Search": "Mở Chạy và tìm kiếm",
    },
}

HEADER = (
    "Project-Id-Version: nozaos\n"
    f"Language: {LANGUAGE}\n"
    "MIME-Version: 1.0\n"
    "Content-Type: text/plain; charset=UTF-8\n"
    "Content-Transfer-Encoding: 8bit\n"
)


def mo_file(entries):
    """The bytes of a gettext .mo file holding these (context, text, new text) entries."""
    pairs = {"": HEADER}
    for context, text, new_text in entries:
        key = text if context is None else f"{context}\x04{text}"
        pairs[key] = new_text
    keys = sorted(pairs, key=lambda k: k.encode())
    originals = [k.encode() for k in keys]
    translations = [pairs[k].encode() for k in keys]

    count = len(keys)
    originals_table = 28
    translations_table = originals_table + 8 * count
    offset = translations_table + 8 * count
    table_o, table_t, data = b"", b"", b""
    for text in originals:
        table_o += struct.pack("<II", len(text), offset + len(data))
        data += text + b"\0"
    for text in translations:
        table_t += struct.pack("<II", len(text), offset + len(data))
        data += text + b"\0"
    header = struct.pack("<IIIIIII", 0x950412DE, 0, count, originals_table, translations_table, 0, 0)
    return header + table_o + table_t + data


def po_string(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = set()
    for domain, entries in NAMES.items():
        path = OUT / f"{domain}.mo"
        path.write_bytes(mo_file(entries))
        wanted.add(path.name)
        print(path.relative_to(OUT.parents[5]))
    for path in OUT.glob("*.mo"):
        if path.name not in wanted:
            path.unlink()
    for language, names in TRANSLATED.items():
        folder = OUT.parents[5] / "translations" / language / "names"
        folder.mkdir(parents=True, exist_ok=True)
        wanted = set()
        for domain, entries in NAMES.items():
            lines = [
                f"# {domain}: the NozaOS names of this KDE program's things, in {language}.",
                "# They win over KDE's own translation. Made by: tools/make-app-names.py",
                'msgid ""',
                'msgstr ""',
                f'"Language: {language}\\n"',
                '"Content-Type: text/plain; charset=UTF-8\\n"',
                "",
            ]
            for context, text, new_text in entries:
                if context is not None:
                    lines.append(f"msgctxt {po_string(context)}")
                lines += [f"msgid {po_string(text)}", f"msgstr {po_string(names[new_text])}", ""]
            path = folder / f"{domain}.po"
            path.write_text("\n".join(lines), encoding="utf-8")
            wanted.add(path.name)
            print(path.relative_to(OUT.parents[5]))
        for path in folder.glob("*.po"):
            if path.name not in wanted:
                path.unlink()


if __name__ == "__main__":
    main()
