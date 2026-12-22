#!/usr/bin/env python3
"""Write the Vietnamese page from the English one.

    python3 website/make_vi.py          # writes site/index.html
    python3 website/make_vi.py --text   # also prints the Vietnamese text to read through

site/en/index.html is the page that is edited by hand. Vietnamese is the
site's default language, so its page is site/index.html, and this script
writes it: the English page with every string in the table below replaced.

When the English page changes, change the matching row here (or add one) and
run the script again. It stops without writing anything if a row's English
text is not in the page the expected number of times, so a changed sentence
cannot be left untranslated by accident. Text that has no row stays English,
which is right for names and commands; --text is how to spot anything else.
"""
import html
import os
import re
import sys

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'site')
s = open(os.path.join(SITE, 'en', 'index.html'), encoding='utf-8').read()

T = [
# ---------------- head
('<html lang="en">', '<html lang="vi">', 1),
('NozaOS: a Linux desktop for people coming from Windows', 'NozaOS: hệ điều hành Linux cho người chuyển từ Windows', 2),
("NozaOS is a desktop Linux distribution that feels familiar to people coming from Windows: a start menu and taskbar where you expect them, Windows programs through Wine, and Fedora's image-based desktop underneath. Local AI and voice control are planned. Early preview, open source.",
 'NozaOS là bản phân phối Linux cho máy tính cá nhân, quen thuộc với người chuyển từ Windows: menu Start và thanh tác vụ ở đúng chỗ bạn quen, chạy chương trình Windows qua Wine, trên nền Fedora dạng ảnh hệ thống. AI chạy cục bộ và điều khiển bằng giọng nói nằm trong kế hoạch. Bản thử nghiệm sớm, mã nguồn mở.', 1),
('A familiar taskbar and start menu, light and dark themes and Windows programs through Wine, on an image-based Fedora foundation. Built-in local AI and voice control are planned. Early preview, open source.',
 'Thanh tác vụ và menu Start quen thuộc, giao diện sáng và tối, chạy chương trình Windows qua Wine, trên nền Fedora dạng ảnh hệ thống. AI chạy cục bộ và điều khiển bằng giọng nói nằm trong kế hoạch. Bản thử nghiệm sớm, mã nguồn mở.', 1),
('<link rel="canonical" href="https://nozaos.com/en/">', '<link rel="canonical" href="https://nozaos.com/">', 1),
('<meta property="og:url" content="https://nozaos.com/en/">', '<meta property="og:url" content="https://nozaos.com/">', 1),
('<meta property="og:locale" content="en_US">\n<meta property="og:locale:alternate" content="vi_VN">',
 '<meta property="og:locale" content="vi_VN">\n<meta property="og:locale:alternate" content="en_US">', 1),

# ---------------- bar
('>Skip to content</a>', '>Chuyển đến nội dung</a>', 1),
('<a class="brand" href="/en/" aria-label="NozaOS home">', '<a class="brand" href="/" aria-label="Trang chủ NozaOS">', 1),
('<nav aria-label="Sections">', '<nav aria-label="Các mục">', 1),
('<a href="#why">Why NozaOS</a>', '<a href="#why">Vì sao NozaOS</a>', 1),
('<a href="#status">Status</a>', '<a href="#status">Hiện trạng</a>', 1),
('<a href="#look">Look</a>', '<a href="#look">Giao diện</a>', 1),
('<a href="#try">Try it</a>', '<a href="#try">Dùng thử</a>', 1),
('<div class="lang" role="group" aria-label="Language">', '<div class="lang" role="group" aria-label="Ngôn ngữ">', 1),
('<a href="/" lang="vi" hreflang="vi" title="Tiếng Việt">VI</a>', '<a href="/" lang="vi" hreflang="vi" title="Tiếng Việt" aria-current="true">VI</a>', 1),
('<a href="/en/" lang="en" hreflang="en" title="English" aria-current="true">EN</a>', '<a href="/en/" lang="en" hreflang="en" title="English">EN</a>', 1),
('aria-label="Switch between light and dark theme" title="Switch theme"', 'aria-label="Chuyển giữa giao diện sáng và tối" title="Đổi giao diện"', 1),

# ---------------- hero
('Early preview &middot; built on Fedora Kinoite', 'Bản thử nghiệm sớm &middot; xây dựng trên Fedora Kinoite', 1),
('<h1>A Linux desktop for people coming from Windows.</h1>', '<h1>Hệ điều hành Linux cho người chuyển từ Windows.</h1>', 1),
("NozaOS puts the taskbar, start menu, settings and keyboard shortcuts where you already expect them, so switching doesn't mean relearning your computer. Next comes AI built into the system, running on your own PC. It is open source and built in the open.",
 'NozaOS đặt thanh tác vụ, menu Start, phần cài đặt và phím tắt đúng ở nơi bạn vốn quen tìm, để chuyển sang Linux không có nghĩa là phải học lại cách dùng máy tính. Bước tiếp theo là AI tích hợp sẵn trong hệ thống, chạy ngay trên máy của bạn. Dự án là mã nguồn mở và được phát triển công khai.', 1),
('<a class="btn btn-primary" href="#try">Try the preview</a>', '<a class="btn btn-primary" href="#try">Dùng thử NozaOS</a>', 1),
('<a class="btn btn-ghost" href="#status">See what works today</a>', '<a class="btn btn-ghost" href="#status">Xem những gì đã có</a>', 1),
('alt="The NozaOS desktop in the light theme: the start menu open above a centred, floating taskbar, with pinned apps, a search box, a list of recent files and desktop icons for Recycle Bin, Home, NozaOS Tips and This PC."',
 'alt="Màn hình NozaOS ở giao diện sáng: menu Start mở phía trên thanh tác vụ nổi, căn giữa, với các ứng dụng đã ghim, ô tìm kiếm, danh sách tệp gần đây và các biểu tượng Recycle Bin, Home, NozaOS Tips, This PC trên màn hình nền."', 1),
('alt="The NozaOS desktop in the dark theme: the start menu open above a centred, floating taskbar, with pinned apps, a search box and a list of recent files."',
 'alt="Màn hình NozaOS ở giao diện tối: menu Start mở phía trên thanh tác vụ nổi, căn giữa, với các ứng dụng đã ghim, ô tìm kiếm và danh sách tệp gần đây."', 1),

# ---------------- why
('<p class="eyebrow">Why NozaOS</p>', '<p class="eyebrow">Vì sao NozaOS</p>', 1),
('<h2>Familiar on the surface, solid underneath.</h2>', '<h2>Quen thuộc ở bề ngoài, vững chắc ở bên trong.</h2>', 1),
('Moving to Linux usually means learning a new desktop on top of everything else. NozaOS takes that part away and keeps the parts of Linux worth switching for.',
 'Chuyển sang Linux thường đồng nghĩa với việc phải làm quen một môi trường làm việc hoàn toàn mới, bên cạnh bao thứ khác. NozaOS gỡ bỏ phần đó và giữ lại những điểm khiến Linux đáng để chuyển sang.', 1),
('<h3>Things are where you expect them</h3>', '<h3>Mọi thứ ở đúng chỗ bạn quen</h3>', 1),
('A centred taskbar and a start menu with pinned apps and search. Window buttons on the right. A clock and system tray in the corner. Ctrl+Shift+Esc opens Task Manager. The layout your hands already know.',
 'Thanh tác vụ nằm giữa và menu Start với các ứng dụng đã ghim cùng ô tìm kiếm. Nút điều khiển cửa sổ ở bên phải. Đồng hồ và khay hệ thống ở góc màn hình. Ctrl+Shift+Esc mở Task Manager. Cách bố trí mà đôi tay bạn đã quen.', 1),
('<h3>Windows programs can come along</h3>', '<h3>Mang theo chương trình Windows</h3>', 1),
('Wine is part of the system, so <code>.exe</code> and <code>.msi</code> files open without any setup. Not every Windows program runs under Wine. For the ones that need more work, Windows apps in the start menu opens Bottles.',
 'Wine là một phần của hệ thống, nên các tệp <code>.exe</code> và <code>.msi</code> mở được mà không cần thiết lập gì. Không phải chương trình Windows nào cũng chạy được với Wine. Với những chương trình cần thiết lập thêm, mục Windows apps trong menu Start sẽ mở Bottles.', 1),
("<h3>Updates that can't half-finish</h3>", '<h3>Cập nhật không bao giờ dở dang</h3>', 1),
('NozaOS is image-based. An update swaps in a complete system image on the next restart, and the previous one stays on disk so you can boot back into it.',
 'NozaOS là hệ thống dạng ảnh (image-based). Mỗi bản cập nhật thay trọn vẹn ảnh hệ thống ở lần khởi động lại kế tiếp, còn bản trước vẫn nằm trên ổ đĩa để bạn có thể khởi động trở lại vào đó.', 1),
('<h3>Updates are signed</h3>', '<h3>Bản cập nhật có chữ ký</h3>', 1),
('Every published image is signed, and the system carries the key to check it. An update is accepted only if its signature is valid.',
 'Mọi ảnh hệ thống được phát hành đều được ký, và hệ thống mang sẵn khóa để kiểm tra. Bản cập nhật chỉ được chấp nhận khi chữ ký hợp lệ.', 1),
('<h3>Security fixes every day</h3>', '<h3>Bản vá bảo mật mỗi ngày</h3>', 1),
("The image is rebuilt daily on top of Fedora Kinoite, so Fedora's security updates arrive without waiting for a NozaOS release.",
 'Ảnh hệ thống được dựng lại hằng ngày trên nền Fedora Kinoite, nên các bản vá bảo mật của Fedora đến với bạn mà không phải chờ một bản phát hành NozaOS.', 1),
('<h3>Nothing hidden</h3>', '<h3>Không có gì bị che giấu</h3>', 1),
('The whole operating system is defined in one public repository and built by GitHub Actions. You can read every change that goes into it.',
 'Toàn bộ hệ điều hành được định nghĩa trong một kho mã công khai và được dựng bằng GitHub Actions. Bạn có thể đọc mọi thay đổi được đưa vào.', 1),

# ---------------- ai
("<p class=\"eyebrow\">Where it's going</p>", '<p class="eyebrow">Định hướng</p>', 1),
('<h2>AI built into the desktop.</h2>', '<h2>AI tích hợp sẵn trong hệ điều hành.</h2>', 1),
('Every future build of NozaOS is planned to ship with AI as part of the system, not as an app you add later. The aim is a computer you can run by saying or typing what you want.',
 'Mọi bản dựng NozaOS trong tương lai đều được lên kế hoạch đi kèm AI như một phần của hệ thống, chứ không phải một ứng dụng cài thêm về sau. Mục tiêu là một chiếc máy tính bạn có thể điều khiển bằng cách nói hoặc gõ ra điều mình muốn.', 1),
('aria-label="Concept: a request bar with the words: Switch to the dark theme and open my Downloads folder, and a microphone button."',
 'aria-label="Minh họa ý tưởng: một thanh nhập yêu cầu với dòng chữ: Chuyển sang giao diện tối và mở thư mục Tải xuống, kèm nút micro."', 1),
('<p aria-hidden="true">Switch to the dark theme and open my Downloads folder</p>', '<p aria-hidden="true">Chuyển sang giao diện tối và mở thư mục Tải xuống</p>', 1),
('A concept of where this is heading. It is planned work and is not in the image yet.',
 'Đây là minh họa cho định hướng sắp tới. Tính năng đang trong kế hoạch và chưa có trong ảnh hệ thống.', 1),
('<h3>Runs on your own PC</h3>', '<h3>Chạy ngay trên máy của bạn</h3>', 1),
("The plan is local AI: models that run on your hardware. That means it can work without an internet connection, and what you ask doesn't have to leave your computer.",
 'Kế hoạch là dùng AI cục bộ: các mô hình chạy trên chính phần cứng của bạn. Nhờ vậy trợ lý có thể hoạt động khi không có kết nối Internet, và những gì bạn yêu cầu không cần phải rời khỏi máy tính.', 1),
('<h3>Voice commands</h3>', '<h3>Ra lệnh bằng giọng nói</h3>', 1),
('Say what you want instead of hunting through menus: open an app, change a setting, find a file.',
 'Nói ra điều bạn muốn thay vì lần tìm trong các menu: mở một ứng dụng, đổi một thiết lập, tìm một tệp.', 1),
('<h3>More than one way to ask</h3>', '<h3>Nhiều cách để yêu cầu</h3>', 1),
('Type a request in plain language, with more ways to direct the system to follow. Voice is one way in, not the only one.',
 'Gõ yêu cầu bằng ngôn ngữ thường ngày, và sẽ còn thêm những cách khác để điều khiển hệ thống. Giọng nói là một lối vào, không phải lối duy nhất.', 1),

# ---------------- status
('<p class="eyebrow">Status</p>', '<p class="eyebrow">Hiện trạng</p>', 1),
('<h2>Where it stands today.</h2>', '<h2>Dự án đang ở đâu.</h2>', 1),
('NozaOS is early. This is what the image contains now, checked on every pushed build by an automated boot test, and what is still to come.',
 'NozaOS vẫn ở giai đoạn đầu. Dưới đây là những gì ảnh hệ thống đã có, được kiểm tra ở mỗi bản dựng bằng quy trình kiểm thử khởi động tự động, và những gì sắp tới.', 1),
('<h3>In the image now</h3>', '<h3>Đã có trong ảnh hệ thống</h3>', 1),
('<span>NozaOS branding, from the boot splash to the About page</span>', '<span>Nhận diện NozaOS, từ màn hình khởi động đến trang Giới thiệu hệ thống</span>', 1),
('<span>NozaOS Light and NozaOS Dark themes, each with its own window frames</span>',
 '<span>Hai giao diện NozaOS Light và NozaOS Dark, mỗi giao diện có khung cửa sổ riêng</span>', 1),
('<span>A centred, floating taskbar</span>', '<span>Thanh tác vụ nổi, căn giữa</span>', 1),
('<span>A start menu with pinned apps, search, recent files and power</span>',
 '<span>Menu Start với ứng dụng đã ghim, tìm kiếm, tệp gần đây và nút nguồn</span>', 1),
('<span>The NozaOS icon set for folders, devices and common apps</span>',
 '<span>Bộ biểu tượng NozaOS cho thư mục, thiết bị và các ứng dụng thông dụng</span>', 1),
('<span>A Settings app grouped the way Windows users expect</span>',
 '<span>Ứng dụng Settings được chia nhóm theo cách người dùng Windows quen thuộc</span>', 1),
('<span>Wine, so Windows programs and installers open without setup</span>',
 '<span>Wine, để chương trình và bộ cài Windows mở được mà không cần thiết lập</span>', 1),
('<span>The Store, with apps from Flathub</span>', '<span>Store, với kho ứng dụng Flathub</span>', 1),
('<span>Signed images, checked on every update</span>', '<span>Ảnh hệ thống có chữ ký, được kiểm tra ở mỗi lần cập nhật</span>', 1),
('<h3>Still to come</h3>', '<h3>Sắp tới</h3>', 1),
('<span>Final wallpapers</span>', '<span>Hình nền chính thức</span>', 1),
('<span>A Settings app of its own</span>', '<span>Ứng dụng Settings riêng của NozaOS</span>', 1),
('<span>Testing on a range of real PCs</span>', '<span>Kiểm thử trên nhiều dòng máy tính thật</span>', 1),
('<span>Built-in AI: local models, voice commands and other AI control</span>', '<span>AI tích hợp: mô hình cục bộ, lệnh giọng nói và các cách điều khiển bằng AI khác</span>', 1),

# ---------------- look
('<p class="eyebrow">Look</p>', '<p class="eyebrow">Giao diện</p>', 1),
('<h2>Light and dark, out of the box.</h2>', '<h2>Sáng và tối, có sẵn ngay từ đầu.</h2>', 1),
('Two matched themes ship with the system: colours, window frames, taskbar, wallpaper and login screen change together.',
 'Hệ thống đi kèm hai giao diện đồng bộ: màu sắc, khung cửa sổ, thanh tác vụ, hình nền và màn hình đăng nhập cùng thay đổi.', 1),
('alt="The NozaOS desktop in the light theme: the Files app showing the Home folder with yellow NozaOS folder icons, above a light floating taskbar."',
 'alt="Màn hình NozaOS ở giao diện sáng: ứng dụng Files hiển thị thư mục Home với các biểu tượng thư mục NozaOS màu vàng, phía trên thanh tác vụ nổi màu sáng."', 1),
('<strong>NozaOS Light.</strong> The default.', '<strong>NozaOS Light.</strong> Giao diện mặc định.', 1),
('alt="The NozaOS desktop in the dark theme: the Files app showing the Home folder in two panes, on a deep navy wallpaper with a dark floating taskbar."',
 'alt="Màn hình NozaOS ở giao diện tối: ứng dụng Files hiển thị thư mục Home trong hai khung, trên hình nền xanh đậm với thanh tác vụ nổi màu tối."', 1),
('<strong>NozaOS Dark.</strong> One switch in Settings.', '<strong>NozaOS Dark.</strong> Chỉ cần một lần chuyển trong Settings.', 1),
('Every screenshot on this page comes from NozaOS installed on a Lenovo laptop.',
 'Mọi ảnh chụp màn hình trên trang này đều lấy từ NozaOS cài trên một máy tính xách tay Lenovo.', 1),
('alt="The start menu in the dark theme, with pinned apps, a search box and recent files."',
 'alt="Menu Start ở giao diện tối, với các ứng dụng đã ghim, ô tìm kiếm và các tệp gần đây."', 1),
('<strong>Start menu in the dark theme.</strong> Pinned apps, search and recent files.',
 '<strong>Menu Start ở giao diện tối.</strong> Ứng dụng đã ghim, ô tìm kiếm và tệp gần đây.', 1),
('alt="The Settings app and Task Manager in the dark theme, side by side on the NozaOS desktop."',
 'alt="Ứng dụng Settings và Task Manager ở giao diện tối, mở cạnh nhau trên màn hình NozaOS."', 1),
('<strong>Settings and Task Manager in the dark theme.</strong>', '<strong>Settings và Task Manager ở giao diện tối.</strong>', 1),
('alt="The Store app in the dark theme, showing popular apps and a list of categories."',
 'alt="Ứng dụng Store ở giao diện tối, hiển thị các ứng dụng phổ biến và danh sách danh mục."', 1),
('<strong>The Store in the dark theme.</strong>', '<strong>Store ở giao diện tối.</strong>', 1),
('alt="The empty NozaOS desktop in the dark theme: a deep navy wallpaper, desktop icons and a dark floating taskbar."',
 'alt="Màn hình nền NozaOS trống ở giao diện tối: hình nền xanh đậm, các biểu tượng trên màn hình và thanh tác vụ nổi màu tối."', 1),
('<strong>The dark desktop.</strong> Wallpaper and taskbar change with the theme.',
 '<strong>Màn hình nền ở giao diện tối.</strong> Hình nền và thanh tác vụ đổi theo giao diện.', 1),
('alt="The Settings app and Task Manager open side by side on the NozaOS desktop: the theme chooser offers NozaOS Light, NozaOS Dark and Automatic, and Task Manager charts processor, graphics, memory and network use."',
 'alt="Ứng dụng Settings và Task Manager mở cạnh nhau trên màn hình NozaOS: phần chọn giao diện có NozaOS Light, NozaOS Dark và Automatic, còn Task Manager vẽ biểu đồ mức dùng bộ xử lý, đồ họa, bộ nhớ và mạng."', 1),
('<strong>Settings and Task Manager.</strong> Settings sit in groups such as System and Bluetooth &amp; devices.',
 '<strong>Settings và Task Manager.</strong> Các thiết lập được xếp theo nhóm như System và Bluetooth &amp; devices.', 1),
('alt="The Store app on the NozaOS desktop, showing its home page of popular apps and a list of categories."',
 'alt="Ứng dụng Store trên màn hình NozaOS, hiển thị trang chủ với các ứng dụng phổ biến và danh sách danh mục."', 1),
('<strong>The Store.</strong> Apps from Flathub.', '<strong>Store.</strong> Ứng dụng từ kho Flathub.', 1),
('alt="The Brightness &amp; Color panel open above the taskbar, with a brightness slider, Night Light and a Dark Mode switch."',
 'alt="Bảng Brightness &amp; Color mở phía trên thanh tác vụ, có thanh trượt độ sáng, Night Light và công tắc Dark Mode."', 1),
('<strong>Dark mode.</strong> One switch in the Brightness &amp; Color panel on the taskbar.',
 '<strong>Chế độ tối.</strong> Một công tắc trong bảng Brightness &amp; Color trên thanh tác vụ.', 1),
('alt="A calendar for December 2026 open above the clock at the right end of the taskbar."',
 'alt="Lịch tháng 12 năm 2026 mở phía trên đồng hồ ở đầu bên phải thanh tác vụ."', 1),
('<strong>Calendar.</strong> A click on the clock.', '<strong>Lịch.</strong> Chỉ cần bấm vào đồng hồ.', 1),

# ---------------- try
('<p class="eyebrow">Try it</p>', '<p class="eyebrow">Dùng thử</p>', 1),
('<h2>Try the preview.</h2>', '<h2>Dùng thử NozaOS.</h2>', 1),
('NozaOS is an early preview for 64-bit Intel and AMD PCs. Use a spare machine or a virtual machine, not a computer you depend on.',
 'NozaOS là bản thử nghiệm sớm dành cho máy tính Intel và AMD 64-bit. Hãy dùng một máy dự phòng hoặc máy ảo, đừng dùng trên chiếc máy bạn cần cho công việc hằng ngày.', 1),
('<span class="tag">Available now</span>', '<span class="tag">Dùng được ngay</span>', 1),
('<h3>Switch from a Fedora Atomic system</h3>', '<h3>Chuyển từ một hệ thống Fedora Atomic</h3>', 1),
('A machine that already runs a Fedora Atomic or Universal Blue system can move to NozaOS with one command, without reinstalling.',
 'Máy đang chạy Fedora Atomic hoặc một hệ thống Universal Blue có thể chuyển sang NozaOS chỉ bằng một lệnh, không cần cài lại.', 1),
('aria-label="Command"', 'aria-label="Lệnh"', 1),
('data-copied="Copied" data-failed="Select and copy">Copy</button>', 'data-copied="Đã sao chép" data-failed="Hãy chọn và sao chép">Sao chép</button>', 1),
('Restart to finish. To return to the system you had before, run <code>sudo bootc rollback</code> and restart.',
 'Khởi động lại để hoàn tất. Để quay về hệ thống trước đó, chạy <code>sudo bootc rollback</code> rồi khởi động lại.', 1),
('<span class="tag quiet">Build it yourself</span>', '<span class="tag quiet">Tự dựng</span>', 1),
('<h3>Install from an ISO</h3>', '<h3>Cài đặt từ tệp ISO</h3>', 1),
('There is no ready-made installer to download yet. The repository includes a workflow that builds an installer ISO on demand, and the README explains how to run it.',
 'Hiện chưa có bộ cài dựng sẵn để tải về. Kho mã có sẵn một workflow dựng tệp ISO cài đặt theo yêu cầu, và README (tiếng Anh) hướng dẫn cách chạy.', 1),
('rel="noopener">Read the build steps</a>', 'rel="noopener">Xem các bước dựng</a>', 1),

# ---------------- band
('<h2 id="band-title">Built in the open. Help shape it.</h2>', '<h2 id="band-title">Phát triển công khai. Cùng góp phần định hình.</h2>', 1),
('Follow the work, report something that broke, or tell us what a long-time Windows user would miss on day one.',
 'Theo dõi tiến độ, báo lại những gì bị lỗi, hoặc cho chúng tôi biết một người dùng Windows lâu năm sẽ thấy thiếu điều gì trong ngày đầu tiên.', 1),
('rel="noopener">View the source</a>', 'rel="noopener">Xem mã nguồn</a>', 1),
('rel="noopener">Report an issue</a>', 'rel="noopener">Báo lỗi</a>', 1),

# ---------------- footer
('<nav aria-label="Project links">', '<nav aria-label="Liên kết dự án">', 1),
('rel="noopener">Source</a>', 'rel="noopener">Mã nguồn</a>', 1),
('rel="noopener">Issues</a>', 'rel="noopener">Báo lỗi</a>', 1),
('rel="noopener">Licence</a>', 'rel="noopener">Giấy phép</a>', 1),
('rel="noopener">Container image</a>', 'rel="noopener">Ảnh container</a>', 1),
('NozaOS is an independent project built on Fedora Kinoite through Universal Blue. It is not affiliated with or endorsed by Microsoft, the Fedora Project or Universal Blue. Windows is a trademark of the Microsoft group of companies; Fedora is a trademark of Red Hat, Inc. The build setup is licensed under Apache-2.0.',
 'NozaOS là một dự án độc lập, xây dựng trên Fedora Kinoite thông qua Universal Blue. Dự án không liên kết với, cũng không được bảo trợ bởi Microsoft, Fedora Project hay Universal Blue. Windows là nhãn hiệu của nhóm công ty Microsoft; Fedora là nhãn hiệu của Red Hat, Inc. Phần thiết lập dựng hệ thống được cấp phép theo Apache-2.0.', 1),
]

bad = []
for en, vi, n in T:
    c = s.count(en)
    if c != n: bad.append((c, n, en[:70]))
if bad:
    for b in bad: print("MISMATCH found=%d want=%d  %s" % b)
    raise SystemExit(1)
for en, vi, n in T:
    s = s.replace(en, vi)

note = ('<!doctype html>\n<!-- Written by website/make_vi.py from en/index.html. '
        'Do not edit this file: edit the English page and the table in that script. -->')
assert s.startswith('<!doctype html>')
s = note + s[len('<!doctype html>'):]
with open(os.path.join(SITE, 'index.html'), 'w', encoding='utf-8') as out:
    out.write(s)
print('wrote site/index.html (%d characters)' % len(s))

if '--text' in sys.argv:
    # Visible text and attribute text, to read through for leftover English.
    body = s[s.index('<body'):]
    body = re.sub(r'<script.*?</script>', '', body, flags=re.S)
    body = re.sub(r'<svg.*?</svg>', '', body, flags=re.S)
    attrs = re.findall(r'(?:alt|aria-label|title)="([^"]+)"', body)
    text = re.sub(r'<[^>]+>', '\n', body)
    print('---- text')
    print('\n'.join(html.unescape(l.strip()) for l in text.split('\n') if l.strip()))
    print('---- alt, aria-label and title')
    print('\n'.join(sorted(set(attrs))))
