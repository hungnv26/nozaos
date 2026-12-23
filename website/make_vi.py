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
('NozaOS: the AI-native Linux for people coming from Windows', 'NozaOS: Linux tích hợp AI cho người chuyển từ Windows', 2),
("NozaOS is a desktop Linux distribution with an AI assistant built into the system, made for people coming from Windows: a start menu and taskbar where you expect them, Windows programs through Wine, and Fedora's image-based desktop underneath. Early preview, open source.",
 'NozaOS là bản phân phối Linux cho máy tính cá nhân có trợ lý AI tích hợp sẵn trong hệ thống, dành cho người chuyển từ Windows: menu Start và thanh tác vụ ở đúng chỗ bạn quen, chạy chương trình Windows qua Wine, trên nền Fedora dạng ảnh hệ thống. Bản thử nghiệm sớm, mã nguồn mở.', 1),
('A Linux desktop with an AI assistant built in: it checks your PC, explains problems in plain words and asks before any big change. A familiar taskbar and start menu, and Windows programs through Wine. Early preview, open source.',
 'Hệ điều hành Linux tích hợp sẵn trợ lý AI: trợ lý kiểm tra máy, giải thích sự cố bằng lời lẽ dễ hiểu và luôn hỏi trước những thay đổi lớn. Thanh tác vụ và menu Start quen thuộc, chạy chương trình Windows qua Wine. Bản thử nghiệm sớm, mã nguồn mở.', 1),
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
('Early preview &middot; AI assistant built in',
 'Bản thử nghiệm sớm &middot; tích hợp sẵn trợ lý AI', 1),
('<h1>The AI-native Linux for people coming from Windows.</h1>', '<h1>Linux tích hợp AI cho người chuyển từ Windows.</h1>', 1),
('NozaOS is a Linux desktop with an AI assistant built in. Ask it why the PC is slow, to change a setting or to find a file; small changes can be undone with one click, and it asks before bigger ones. The taskbar, start menu and settings sit where a Windows user expects them, and it is all open source.',
 'NozaOS là hệ điều hành Linux tích hợp sẵn trợ lý AI. Hãy hỏi vì sao máy chạy chậm, nhờ đổi một cài đặt hay tìm một tệp; thay đổi nhỏ có thể hoàn tác bằng một lần bấm, còn thay đổi lớn thì trợ lý luôn hỏi trước. Thanh tác vụ, menu Start và phần cài đặt nằm đúng ở nơi người dùng Windows quen tìm, và toàn bộ là mã nguồn mở.', 1),
('<a class="btn btn-primary" href="#try">Try the preview</a>', '<a class="btn btn-primary" href="#try">Dùng thử NozaOS</a>', 1),
('<a class="btn btn-ghost" href="#status">See what works today</a>', '<a class="btn btn-ghost" href="#status">Xem những gì đã có</a>', 1),
('alt="The NozaOS desktop in the light theme: the start menu open above a centred, floating taskbar, with pinned apps, a search box and a list of recent files. A tooltip on the taskbar\'s chat button reads: NozaOS Assistant. Ask a question, or check how this PC is doing."',
 'alt="Màn hình NozaOS ở giao diện sáng: menu Start mở phía trên thanh tác vụ nổi, căn giữa, với các ứng dụng đã ghim, ô tìm kiếm và danh sách tệp gần đây. Chú thích trên nút trò chuyện của thanh tác vụ ghi: NozaOS Assistant. Đặt câu hỏi, hoặc kiểm tra tình trạng của máy tính này."', 1),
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
('<p class="eyebrow">Built-in AI</p>',
 '<p class="eyebrow">AI tích hợp sẵn</p>', 1),
('<h2>An AI assistant, built into your PC.</h2>',
 '<h2>Trợ lý AI, có sẵn ngay trong máy tính của bạn.</h2>', 1),
('NozaOS comes with an assistant. Open it from the taskbar and ask for help in your own words: it checks what is wrong with your PC, explains it simply and can do small jobs for you.',
 'NozaOS đi kèm một trợ lý. Mở trợ lý từ thanh tác vụ và nhờ giúp đỡ bằng lời lẽ của chính bạn: trợ lý kiểm tra xem máy đang gặp vấn đề gì, giải thích dễ hiểu và có thể làm giúp bạn những việc nhỏ.', 1),
('/video/assistant-dark-mode-en.mp4', '/video/assistant-dark-mode-vi.mp4', 2),
('/img/assistant-dark-mode-en.webp', '/img/assistant-dark-mode-vi.webp', 2),
('/video/assistant-disk-checkup-en.mp4', '/video/assistant-disk-checkup-vi.mp4', 1),
('/img/assistant-disk-checkup-en.webp', '/img/assistant-disk-checkup-vi.webp', 1),
('/video/assistant-open-app-en.mp4', '/video/assistant-open-app-vi.mp4', 1),
('/img/assistant-open-app-en.webp', '/img/assistant-open-app-vi.webp', 1),
('aria-label="Screen recording: the NozaOS Assistant carries out the example chosen beside it."',
 'aria-label="Đoạn ghi màn hình: Trợ lý NozaOS thực hiện ví dụ được chọn bên cạnh."', 1),
('</svg>Watch: &ldquo;turn on dark mode&rdquo;</button>', '</svg>Xem: &ldquo;bật chế độ tối&rdquo;</button>', 1),
('</svg>Watch: a disk space check-up</button>', '</svg>Xem: kiểm tra dung lượng đĩa</button>', 1),
('</svg>Watch: &ldquo;open the spreadsheet app&rdquo;</button>', '</svg>Xem: &ldquo;mở ứng dụng bảng tính&rdquo;</button>', 1),
('<h3>Ask in your own words</h3>',
 '<h3>Hỏi bằng lời lẽ của bạn</h3>', 1),
('Click the chat button on the taskbar, or press Win+C, and type what you want to know, such as &ldquo;Why does my Wi-Fi keep dropping?&rdquo;',
 'Bấm nút trò chuyện trên thanh tác vụ, hoặc nhấn Win+C, rồi gõ điều bạn muốn biết, chẳng hạn &ldquo;Vì sao Wi-Fi của tôi hay bị rớt?&rdquo;', 1),
('<h3>Check your PC with one click</h3>',
 '<h3>Kiểm tra máy chỉ với một lần bấm</h3>', 1),
('Five check-ups look at a slow PC, Wi-Fi and network, disk space, crashed apps and updates, then tell you what they found in plain words. They work even with the AI switched off.',
 'Năm mục kiểm tra xem xét máy chạy chậm, Wi-Fi và mạng, dung lượng ổ đĩa, ứng dụng bị lỗi và bản cập nhật, rồi cho bạn biết kết quả bằng lời lẽ dễ hiểu. Các mục này hoạt động ngay cả khi AI đang tắt.', 1),
('<h3>Let it do small jobs</h3>',
 '<h3>Nhờ trợ lý làm những việc nhỏ</h3>', 1),
('Open an app, switch to the dark theme, change the volume, find a file. Small changes like these happen straight away and one button undoes the last one. Before anything bigger, it asks.',
 'Mở một ứng dụng, chuyển sang giao diện tối, chỉnh âm lượng, tìm một tệp. Những thay đổi nhỏ như vậy được làm ngay và một nút bấm sẽ hoàn tác thay đổi gần nhất. Với việc lớn hơn, trợ lý luôn hỏi trước.', 1),
('<h3 class="sub">You stay in control.</h3>',
 '<h3 class="sub">Bạn luôn nắm quyền kiểm soát.</h3>', 1),
('alt="The Settings page for AI in NozaOS: a choice of where the assistant\'s answers come from (Off, An online service, or Another computer on my network), two privacy switches, and a Recent activity list of everything the assistant did with the answer given each time."',
 'alt="Trang Settings dành cho AI trong NozaOS: phần chọn nơi trợ lý lấy câu trả lời (Tắt, Dịch vụ trực tuyến, hoặc Máy tính khác trong mạng), hai công tắc quyền riêng tư, và danh sách Hoạt động gần đây ghi lại mọi việc trợ lý đã làm cùng câu trả lời của bạn mỗi lần."', 1),
("<strong>Settings &gt; AI.</strong> Choose where the assistant's answers come from and what it may do, and see everything it has done.",
 '<strong>Settings &gt; AI.</strong> Chọn nơi trợ lý lấy câu trả lời và những việc trợ lý được phép làm, đồng thời xem lại mọi việc trợ lý đã làm.', 1),
('<h3>Off until you turn it on</h3>',
 '<h3>Tắt cho đến khi bạn bật</h3>', 1),
('On a new PC the assistant is off and nothing is sent anywhere. The check-ups work without it.',
 'Trên máy mới, trợ lý ở trạng thái tắt và không có gì được gửi đi đâu cả. Các mục kiểm tra máy tính vẫn hoạt động mà không cần trợ lý.', 1),
('<h3>You choose where answers come from</h3>',
 '<h3>Bạn chọn nơi lấy câu trả lời</h3>', 1),
('The assistant needs an AI model to answer. Connect it to an online AI service you have an account with, or to another computer on your network that runs one. NozaOS does not include a model of its own yet.',
 'Trợ lý cần một mô hình AI để trả lời. Hãy kết nối trợ lý với một dịch vụ AI trực tuyến mà bạn có tài khoản, hoặc với một máy tính khác trong mạng của bạn đang chạy mô hình. NozaOS hiện chưa kèm sẵn mô hình nào.', 1),
('<h3>Nothing happens behind your back</h3>',
 '<h3>Không có gì diễn ra sau lưng bạn</h3>', 1),
('A small change to a setting is noted under the answer and can be undone; one switch makes the assistant ask first for those too. Bigger jobs always need your yes, and one that needs administrator rights asks for your password. Settings &gt; AI lists everything the assistant did.',
 'Thay đổi nhỏ về cài đặt được ghi ngay dưới câu trả lời và có thể hoàn tác; bật một công tắc là trợ lý sẽ hỏi trước cả những thay đổi đó. Việc lớn hơn luôn cần bạn đồng ý, và việc cần quyền quản trị sẽ hỏi mật khẩu của bạn. Settings &gt; AI liệt kê mọi việc trợ lý đã làm.', 1),
('<p class="note">Coming later: voice, help with what is on your screen, and a model that runs on the PC itself.</p>',
 '<p class="note">Sẽ có sau: giọng nói, trợ giúp về những gì đang hiển thị trên màn hình, và mô hình chạy ngay trên máy.</p>', 1),

# ---------------- vietnamese
('<a href="#vietnamese">Vietnamese</a>', '<a href="#vietnamese">Tiếng Việt</a>', 1),
('<p class="eyebrow">Vietnamese</p>', '<p class="eyebrow">Tiếng Việt</p>', 1),
('<h2>NozaOS speaks Vietnamese.</h2>', '<h2>NozaOS nói tiếng Việt.</h2>', 1),
("Choose Tiếng Việt when you install, or switch one account later in Settings. The desktop, NozaOS's own apps and the assistant then work in Vietnamese, and Telex typing is switched on for you.",
 'Chọn Tiếng Việt khi cài đặt, hoặc đổi riêng cho một tài khoản sau đó trong Cài đặt. Khi đó bàn làm việc, các ứng dụng của NozaOS và trợ lý đều dùng tiếng Việt, và kiểu gõ Telex được bật sẵn cho bạn.', 1),
('alt="The NozaOS Assistant panel in Vietnamese: a slow-PC check-up reporting that memory and the processor are fine, followed by the assistant\'s explanation in Vietnamese, with the five PC check-up buttons and a box to type a question below."',
 'alt="Bảng Trợ lý NozaOS bằng tiếng Việt: mục kiểm tra Máy chậm báo bộ nhớ và bộ xử lý đều ổn, tiếp theo là lời giải thích của trợ lý bằng tiếng Việt, phía dưới có năm nút kiểm tra máy tính và ô nhập câu hỏi."', 1),
('<h3>The desktop in Vietnamese</h3>', '<h3>Bàn làm việc bằng tiếng Việt</h3>', 1),
('The start menu, taskbar, Settings, Files, This PC and the app names are translated, with the words Vietnamese Windows users already know: Cài đặt, Thùng rác, Máy tính này.',
 'Menu Bắt đầu, thanh tác vụ, Cài đặt, Tệp, Máy tính này và tên các ứng dụng đều đã được dịch, dùng những từ quen thuộc với người dùng Windows tiếng Việt: Cài đặt, Thùng rác, Máy tính này.', 1),
('<h3>Telex typing, already set up</h3>', '<h3>Kiểu gõ Telex, bật sẵn</h3>', 1),
('An account in Vietnamese gets Telex typing from its first sign-in: type <code>tieengs Vieetj</code> and get &ldquo;tiếng Việt&rdquo;. Ctrl+Space switches between Vietnamese and plain typing.',
 'Tài khoản dùng tiếng Việt có sẵn kiểu gõ Telex ngay từ lần đăng nhập đầu tiên: gõ <code>tieengs Vieetj</code> sẽ ra &ldquo;tiếng Việt&rdquo;. Ctrl+Space chuyển giữa gõ tiếng Việt và gõ thường.', 1),
('<h3>An assistant that answers in Vietnamese</h3>', '<h3>Trợ lý trả lời bằng tiếng Việt</h3>', 1),
('The check-ups, what they find and the questions before a change are in Vietnamese, and the assistant answers in Vietnamese too. How good its answers are depends on the AI model you choose.',
 'Các mục kiểm tra, kết quả kiểm tra và câu hỏi trước mỗi thay đổi đều bằng tiếng Việt, và trợ lý cũng trả lời bằng tiếng Việt. Câu trả lời hay đến đâu còn tuỳ vào mô hình AI bạn chọn.', 1),
('alt="The NozaOS desktop in Vietnamese: the start menu open with its search box, pinned apps such as Tệp, Cài đặt, Cửa hàng and Trình quản lý tác vụ, a list of recent files, and desktop icons named Thùng rác, Máy tính này and Mẹo dùng NozaOS."',
 'alt="Bàn làm việc NozaOS bằng tiếng Việt: menu Bắt đầu đang mở với ô tìm kiếm, các ứng dụng đã ghim như Tệp, Cài đặt, Cửa hàng và Trình quản lý tác vụ, danh sách tệp gần đây, cùng các biểu tượng Thùng rác, Máy tính này và Mẹo dùng NozaOS trên bàn làm việc."', 1),
('<figcaption><strong>The start menu in Vietnamese.</strong> The search box, the pinned apps and the desktop icons carry their Vietnamese names.</figcaption>',
 '<figcaption><strong>Menu Bắt đầu bằng tiếng Việt.</strong> Ô tìm kiếm, các ứng dụng đã ghim và biểu tượng trên bàn làm việc đều mang tên tiếng Việt.</figcaption>', 1),
('<p class="note">Still in English: the names of some Settings pages. The installer has not been checked in Vietnamese yet.</p>',
 '<p class="note">Còn bằng tiếng Anh: tên của một số trang trong Cài đặt. Bộ cài chưa được kiểm tra bằng tiếng Việt.</p>', 1),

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
('<span>Vietnamese: the desktop, the assistant and Telex typing</span>',
 '<span>Tiếng Việt: bàn làm việc, trợ lý và kiểu gõ Telex</span>', 1),
('<span>The NozaOS Assistant: chat from the taskbar, five PC check-ups, and small jobs you can undo</span>',
 '<span>NozaOS Assistant: trò chuyện từ thanh tác vụ, năm mục kiểm tra máy tính và những việc nhỏ có thể hoàn tác</span>', 1),
('<span>For the assistant: voice, help with what is on your screen, and a model that runs on the PC itself</span>',
 '<span>Cho trợ lý: giọng nói, trợ giúp về những gì đang hiển thị trên màn hình và mô hình chạy ngay trên máy</span>', 1),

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
('<span class="tag">For most PCs</span>', '<span class="tag">Dành cho hầu hết máy tính</span>', 1),
('<h3>Install from an ISO</h3>', '<h3>Cài đặt từ tệp ISO</h3>', 1),
('Download the installer, write it to a USB stick of 16 GB or more, and start a 64-bit Intel or AMD PC from it. The install guide walks through each step.',
 'Tải bộ cài về, ghi vào USB có dung lượng từ 16 GB trở lên, rồi khởi động máy tính dùng bộ xử lý Intel hoặc AMD 64-bit từ USB đó. Hướng dẫn cài đặt trình bày từng bước.', 1),
('</svg>Download the ISO</a>', '</svg>Tải tệp ISO</a>', 1),
('href="https://github.com/hungnv26/nozaos/blob/main/docs/user-guide.md" rel="noopener">Read the install guide</a>',
 'href="https://github.com/hungnv26/nozaos/blob/main/docs/user-guide.vi.md" rel="noopener">Xem hướng dẫn cài đặt</a>', 1),
('· 8.5 GB · built 23 December 2026</p>',
 '· 8,5 GB · dựng ngày 23 tháng 12 năm 2026</p>', 1),
('<p class="file">SHA-256 checksum: ', '<p class="file">Mã kiểm tra SHA-256: ', 2),
('<span class="tag">For Nvidia graphics cards</span>', '<span class="tag">Dành cho card đồ hoạ Nvidia</span>', 1),
("<h3>ISO with Nvidia's driver</h3>", '<h3>Tệp ISO có sẵn trình điều khiển Nvidia</h3>', 1),
("The same NozaOS with Nvidia's driver built in, for a PC with an Nvidia graphics card. Write it to a USB stick and install it the same way. Not tested yet: it has not been installed on a real Nvidia PC, and it does not pass the automated install test, which runs on a machine with no Nvidia card.",
 'Vẫn là NozaOS, có sẵn trình điều khiển của Nvidia, dành cho máy tính có card đồ hoạ Nvidia. Cách ghi vào USB và cài đặt giống như bản thường. Chưa được kiểm chứng: phiên bản này chưa được cài trên máy thật có card Nvidia và chưa qua được bài thử cài đặt tự động, vốn chạy trên máy không có card Nvidia.', 1),
('</svg>Download the Nvidia ISO</a>', '</svg>Tải tệp ISO cho Nvidia</a>', 1),
('· 9.4 GB · built 23 December 2026</p>',
 '· 9,4 GB · dựng ngày 23 tháng 12 năm 2026</p>', 1),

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
