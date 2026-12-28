# Hướng dẫn sử dụng NozaOS

NozaOS là một hệ điều hành cho máy tính cá nhân, có giao diện và cách dùng rất giống
Windows và chạy được nhiều chương trình Windows. Hướng dẫn này nói về cách đưa NozaOS vào
máy tính và những bước đầu tiên sau đó.

Bản tiếng Anh: [user-guide.md](user-guide.md).

NozaOS đang ở phiên bản 0.1 và vẫn đang được thử nghiệm. Đến nay hệ thống mới được cài
trên một máy tính thật, chiếc Lenovo ThinkPad X280. Hãy sao lưu mọi thứ bạn không thể để
mất.

## Bạn cần gì

- Một máy tính có bộ xử lý Intel hoặc AMD 64-bit. Máy có card đồ hoạ Nvidia chưa được
  thử nghiệm.
- Ít nhất 4 GB bộ nhớ và 40 GB dung lượng đĩa; 8 GB bộ nhớ thì dùng thoải mái hơn.
- Một USB từ 16 GB trở lên. Mọi thứ trên USB sẽ bị xoá.
- Kết nối internet trong và sau khi cài đặt.

**Việc cài đặt sẽ xoá sạch ổ đĩa bạn cài lên.** Chạy NozaOS song song với Windows trên
cùng một ổ đĩa chưa được thử nghiệm.

## 1. Tải trình cài đặt

Trình cài đặt là một tệp duy nhất, `nozaos-x86_64.iso` (khoảng 8,5 GB). Tải về từ
[nozaos.com](https://nozaos.com/en/#try). Trang đó ghi mã kiểm tra SHA-256 của tệp, và có
một tệp mã kiểm tra nằm cạnh tệp ISO, cùng địa chỉ, thêm đuôi `.sha256`.

Bản dựng mới hơn bản trên trang web có thể tải thẳng từ GitHub: mở lượt chạy thành công
mới nhất của
[quy trình Installer ISO](https://github.com/hungnv26/nozaos/actions/workflows/installer-iso.yml)
và tải `nozaos-installer-iso` (cần có tài khoản GitHub, và GitHub xoá tệp sau 14 ngày).

## 2. Ghi vào USB

Chép tệp vào USB thì không dùng được; phải ghi bằng một công cụ.

- **Windows:** dùng [Rufus](https://rufus.ie). Chọn USB và tệp ISO, bấm Start, và khi
  được hỏi thì chọn **DD Image mode**.
  [Fedora Media Writer](https://fedoraproject.org/workstation/download) với mục "Select
  .iso file" cũng dùng được.
- **Mac:** trong terminal, từ kho mã này: `sudo tools/write-usb.sh nozaos-x86_64.iso`
  liệt kê các USB, còn `sudo tools/write-usb.sh nozaos-x86_64.iso disk5` ghi vào USB bạn
  chỉ định rồi kiểm tra bản ghi.
- **Linux:** `sudo dd if=nozaos-x86_64.iso of=/dev/sdX bs=4M status=progress conv=fsync`,
  trong đó `/dev/sdX` là USB. Hãy kiểm tra tên hai lần: `dd` ghi đè lên bất cứ thứ gì nó
  được trỏ tới.

## 3. Khởi động máy tính từ USB

Cắm USB, bật máy và nhấn phím mở trình đơn khởi động, thường là F12 (Lenovo, Dell), F9
hoặc Esc (HP), F8 hoặc Esc (Asus), F2 hoặc F12 (Acer). Chọn USB, rồi chọn **Install
NozaOS**.

Nếu không thấy USB trong danh sách hoặc máy không khởi động từ USB, hãy tắt Secure Boot
trong màn hình thiết lập của máy rồi thử lại. NozaOS khi bật Secure Boot chưa được thử
nghiệm.

## 4. Cài đặt

1. Chọn ngôn ngữ. Chọn **Tiếng Việt** thì cả máy tính sẽ dùng tiếng Việt.
2. Ở màn hình tổng quan, mở mục **Nơi cài đặt**, chọn ổ
   đĩa và xác nhận. Đây là bước xoá ổ đĩa.
3. Mở mục **Tạo người dùng**, nhập tên và mật khẩu của bạn. Chỉnh múi
   giờ nếu chưa đúng.
4. Bấm **Bắt đầu cài đặt** và chờ. Khởi động lại khi được báo,
   và rút USB ra.

Nếu bạn bỏ qua bước tạo tài khoản, NozaOS sẽ hỏi ở lần khởi động đầu tiên.

### Cài bên cạnh Windows, trên cùng một ổ đĩa

1. **Trong Windows:** sao lưu tệp của bạn sang nơi khác, và lưu khoá khôi phục BitLocker nếu
   bạn dùng BitLocker. Trong Disk Management, tạo ít nhất 40 GB dung lượng **Unallocated**:
   thu nhỏ một phân vùng, hoặc xoá phân vùng không còn cần (không bao giờ xoá C:, EFI System
   hay Recovery).
2. **Trong bộ cài:** ở **Nơi cài đặt**, chọn ổ đĩa đó, giữ **Tự động**, không đánh dấu ô
   **Lấy thêm dung lượng…** rồi bấm **Xong**. Nếu bộ cài báo không đủ dung lượng hoặc đề nghị
   xoá thứ gì, hãy quay lại: chưa có gì bị thay đổi.
3. **Sau đó** máy sẽ khởi động vào NozaOS. Muốn vào Windows, mở menu khởi động của máy (bước 3
   ở trên) và chọn **Windows Boot Manager**. Trong menu đó NozaOS có tên là **Fedora**.

Cách này đã được thử trên một máy ảo có phần thay thế cho Windows; các phân vùng và tệp của nó
vẫn giữ nguyên. Chưa thử với một Windows thật.

## 5. Những bước đầu tiên

- **Menu Bắt đầu:** nút ở giữa thanh tác vụ, hoặc phím Windows. Trong đó có các ứng dụng
  đã ghim, các ứng dụng bạn dùng nhiều nhất và các tệp gần đây. Nút tròn ở góc dưới bên
  phải để **Ngủ, Khởi động lại và Tắt máy**; bấm vào tên của bạn để **Khoá, Đăng xuất**
  và mở cài đặt tài khoản. Bên cạnh nút tròn là Tài liệu, Tải về, Ảnh và Cài đặt. Trong
  **Tất cả ứng dụng ›**, nhấn một chữ cái để tới các ứng dụng bắt đầu bằng chữ đó.
- **Bấm chuột phải vào một ứng dụng** trong menu Bắt đầu hoặc trong Tất cả ứng dụng để
  ghim nó vào menu Bắt đầu hay thanh tác vụ, hoặc gỡ cài đặt ứng dụng lấy từ Cửa hàng.
  Muốn ẩn các ứng dụng dùng nhiều nhất hoặc chọn thư mục, bấm chuột phải vào nút Bắt đầu.
- **Tất cả ứng dụng:** nút có chín chấm trên thanh tác vụ, ngay sau nút Bắt đầu, mở
  một khung với các ứng dụng dùng nhiều nhất ở trên và mọi ứng dụng ở dưới. Nhập vài chữ cái của tên để thu hẹp danh sách (gõ "tep"
  cũng tìm thấy "Tệp"), rồi bấm vào ứng dụng hoặc nhấn Enter. Nhấn Esc, hoặc bấm ra
  ngoài khung, để đóng.
- **Thanh tác vụ hiện các ứng dụng đang mở**, và lúc đầu không có ứng dụng nào khác. Để
  giữ một ứng dụng ở đó, bấm chuột phải vào nó trong Tất cả ứng dụng và chọn **Ghim vào
  thanh tác vụ**, hoặc mở nó, bấm chuột phải vào biểu tượng của nó trên thanh tác vụ và
  ghim lại.
- **Tìm kiếm:** gõ trong menu Bắt đầu, hoặc nhấn Win+S. Nếu muốn có thêm nút tìm kiếm
  trên thanh tác vụ, hãy bật nó trong **Cài đặt > Cá nhân hoá > Thanh tác vụ**.
- **Để cửa sổ dùng hết chiều cao màn hình,** hãy cho thanh tác vụ ẩn đi: cũng trên trang đó,
  chọn **Khi cửa sổ cần chỗ** hoặc **Luôn luôn**. Thanh hiện lại khi bạn đẩy chuột vào mép
  dưới màn hình.
- **Tệp:** Win+E. **Cài đặt:** Win+I. **Trình quản lý tác vụ:** Ctrl+Shift+Esc.
  **Chạy và tìm kiếm:** Win+R hoặc Win+S. **Mọi cửa sổ đang mở:** Win+Tab.
- **Bàn làm việc để trống** lúc đầu. **Thùng rác**, **Máy tính này** (các thư mục và ổ đĩa
  của bạn) và **Mẹo dùng NozaOS** (thứ gì nằm ở đâu) có một hàng riêng trong menu Bắt đầu,
  bên dưới các tệp gần đây. Bấm chuột phải vào Thùng rác để dọn sạch nó.
- **Cửa hàng** dùng để cài ứng dụng. Vài phút sau lần khởi động đầu tiên, NozaOS tự bắt
  đầu cài LibreOffice (tệp Word, Excel và PowerPoint), Thunderbird (thư điện tử) và
  Bottles (ứng dụng Windows), tổng cộng khoảng 1,7 GB; chúng hiện trong menu Bắt đầu khi
  đã sẵn sàng.

## Hai diện mạo: Tiêu chuẩn và Tối giản

NozaOS bắt đầu với diện mạo **Tiêu chuẩn**: thanh tác vụ ở dưới với menu Bắt đầu. Diện mạo
**Tối giản** có một thanh mỏng ở trên, một thanh ứng dụng ở dưới và các góc vuông.

- **Cách đổi:** Cài đặt > Cá nhân hoá > **Diện mạo**, rồi bấm vào một trong hai bức ảnh.
  Việc này mất vài giây; các thanh biến mất rồi hiện lại, các cửa sổ đang mở vẫn mở.
- **Những gì của bạn được giữ nguyên.** Mỗi diện mạo giữ các ứng dụng đã ghim riêng, để dùng
  lại khi bạn quay về. Hình nền do bạn tự chọn được giữ ở cả hai.
- **Trên cùng trang đó:** sáng hoặc tối, màu nhấn của diện mạo Tối giản (xanh dương, than chì,
  xanh thông hoặc đồng), và thanh trong suốt. Hãy tắt thanh trong suốt nếu cửa sổ di chuyển
  chậm.
- **Trong diện mạo Tối giản:** logo ở góc trên bên trái có Giới thiệu về máy tính này, Cài
  đặt, Cửa hàng, Ngủ, Khởi động lại, Tắt máy, Khoá và Đăng xuất. Bên cạnh là các menu của ứng
  dụng đang dùng; Firefox, LibreOffice và một số ứng dụng khác giữ menu trong cửa sổ của
  chúng. Thanh ứng dụng có tất cả ứng dụng, Hỏi NozaOS, các ứng dụng của bạn và Thùng rác. Thanh
  này trượt đi khi có cửa sổ nằm trên chỗ của nó; đẩy chuột vào giữa mép dưới để thấy lại,
  hoặc giữ nó luôn hiện trong Cài đặt > Cá nhân hoá > Thanh tác vụ. Ba
  ô vuông ở góc trên bên trái của cửa sổ dùng để đóng, thu nhỏ và phóng to cửa sổ.
- **Phím tắt giống nhau ở cả hai diện mạo.** Chỉ có phím Windows mở thứ khác: trong diện mạo
  Tối giản, đó là ô tìm kiếm ở giữa màn hình.
- Màn hình đăng nhập giống nhau cho cả hai.

## Tiếng Việt

- **Cả máy tính dùng tiếng Việt:** chọn Tiếng Việt ở bước đầu của trình cài đặt. Màn
  hình đăng nhập, bàn làm việc và các ứng dụng của NozaOS sẽ dùng tiếng Việt.
- **Đổi một tài khoản sang tiếng Việt về sau:** Cài đặt > Thời gian và ngôn ngữ > Ngôn
  ngữ, chọn Tiếng Việt, rồi đăng xuất và đăng nhập lại. Hoặc nhờ trợ lý: "đổi ngôn ngữ
  sang tiếng Việt". Màn hình đăng nhập có nút riêng ở trang đó.
- **Gõ tiếng Việt:** tài khoản dùng tiếng Việt được bật sẵn kiểu gõ Telex (Unikey) ở lần
  đăng nhập đầu tiên: gõ `tieengs Vieetj` sẽ ra "tiếng Việt". **Ctrl+Space** chuyển giữa
  gõ tiếng Việt và gõ thường. Kiểu gõ VNI và các lựa chọn khác nằm trong Cài đặt > Thời
  gian và ngôn ngữ > Cấu hình kiểu gõ, ở phần thiết lập của Unikey. Với tài khoản dùng
  tiếng Anh, bạn tự bật trong Cài đặt > Bàn phím > Bàn phím ảo: chọn Fcitx 5.
- **Phần còn là tiếng Anh:** những phần của các ứng dụng mà nhà phát triển chưa dịch. Tên các thư mục trong thư mục nhà theo ngôn ngữ lúc tài
  khoản được tạo.

## Chương trình Windows

Bấm đúp vào tệp `.exe` hoặc `.msi` để chạy. **Ứng dụng Windows** trong menu Bắt đầu
(Bottles) cài đặt và quản lý chúng; **Cài đặt > Ứng dụng Windows** cho biết mọi thứ đã sẵn
sàng hay chưa.

Không phải chương trình Windows nào cũng chạy được. Nhiều ứng dụng và trò chơi chạy được.
Trò chơi có phần chống gian lận chạy bên trong chính Windows thì không, và một số phiên bản
mới của các bộ phần mềm văn phòng, thiết kế lớn cũng vậy. **Trò chơi** trong menu Bắt đầu
đưa bạn đến Steam, nơi chạy được phần lớn kho trò chơi Windows của mình.

## Chuyển từ Windows sang

- **Chuyển tệp từ Windows** (trong menu Start) sao chép tài liệu, ảnh, nhạc, video, tệp
  trên màn hình nền và dấu trang trình duyệt của bạn từ một ổ đĩa Windows: ổ đĩa của máy
  tính cũ lắp trong hộp USB, hoặc Windows trên một ổ đĩa khác của máy tính này. Bạn chọn
  người dùng và những gì cần sao chép. Bản sao nằm trong các thư mục tên "Từ Windows"; ổ
  đĩa Windows chỉ được đọc. Ổ đĩa khoá bằng BitLocker phải được mở khoá trước (mở Tệp, bấm
  vào ổ đĩa rồi nhập mật khẩu hoặc khoá khôi phục), và Windows phải được tắt hẳn, không
  ngủ đông.
- **Ổ đĩa đám mây** (trong menu Start) hiển thị OneDrive, Dropbox hoặc Google Drive thành
  một thư mục trong Tệp. Bạn đăng nhập trên trang của chính nhà cung cấp. Tệp được tải về
  khi mở, nên ổ đĩa cần có Internet; đây không phải bản sao thứ hai để dùng khi không có
  mạng.
- **Thêm ứng dụng web** (trong menu Start) biến một trang web thành ứng dụng có cửa sổ
  riêng, biểu tượng trên thanh tác vụ và thông báo, dành cho dịch vụ trò chuyện hoặc thư
  điện tử chưa có ứng dụng ở đây.
- **Cài đặt > Bảo mật** cho thấy trên một trang: tường lửa có đang bật không, có bản cập
  nhật nào đang chờ không, ổ đĩa có được mã hoá và Secure Boot có đang bật không.
- **Sao lưu**, **Điện thoại** (KDE Connect), ứng dụng máy quét, ứng dụng camera và VLC để
  xem video, nghe nhạc đã được cài sẵn. Chưa có gì được sao lưu cho đến khi bạn thiết lập
  một bản sao lưu.

## Trợ lý NozaOS

Ô **Hỏi NozaOS…** trên thanh tác vụ chính là **Trợ lý NozaOS**. Bấm vào ô, nhập câu hỏi
bằng lời của chính bạn ("bật chế độ tối", "sao máy tôi chậm?") rồi nhấn Enter: bảng trợ lý
mở ra với câu hỏi đã được hỏi sẵn. Phím **Win+C** cũng mở bảng này, và phím trợ lý trên
các bàn phím đời mới cũng vậy. Hình bong bóng ở đầu trái của ô là một nút: bấm để mở cuộc
trò chuyện, bấm lần nữa để đóng. Trên màn hình hẹp, ô này thu lại thành một nút hình bong
bóng thoại.

Bạn không cần quay về thanh tác vụ mới gặp được trợ lý:

- **Trong ứng dụng Tệp**, nhấp chuột phải vào một tệp hoặc thư mục rồi chọn **Hỏi trợ
  lý**. Bảng mở ra và đã biết bạn nói về tệp nào (tên và thư mục của nó; nội dung tệp
  không được đọc, trừ khi bạn yêu cầu và mức bạn chọn cho phép).
- **Trong Cài đặt**, các trang của NozaOS có nút **Hỏi về trang này** ở góc trên bên phải.
- **Một thông báo có thể đề nghị giúp đỡ** khi ổ đĩa sắp đầy, một ứng dụng liên tục bị
  lỗi, hoặc một bản cập nhật đã chờ khởi động lại nhiều ngày. **Xem thử** mở trợ lý với
  lượt kiểm tra đó; **Để sau** đóng thông báo. Mỗi ngày có nhiều nhất một thông báo như
  vậy. **Tắt các thông báo này** chấm dứt chúng, và công tắc của chúng nằm trong **Cài
  đặt > AI**. Để tìm ra những việc này, trợ lý chỉ xem trên máy tính này; không có gì
  được gửi đi đâu cả.

**Trợ lý có thể xem màn hình khi bạn yêu cầu.** "Cửa sổ này là gì?" hay "lỗi này nghĩa là
gì?": trợ lý hỏi **Cho trợ lý xem màn hình của bạn?**, và khi bạn đồng ý, trợ lý chụp một
ảnh toàn bộ màn hình, gửi đến dịch vụ AI của bạn để trả lời câu hỏi đó và không lưu ảnh ở
đâu cả. Bảng trợ lý tự lánh đi trong lúc chụp để không nằm trong ảnh. Hãy đóng trước những
gì bạn không muốn có trong ảnh; tính năng này cần một mô hình nhận được hình ảnh.

**Trợ lý lập trình, nếu bạn viết mã.** NozaOS không kèm sẵn trợ lý lập trình nào, nhưng
**Cài đặt > AI > Trợ lý lập trình** giúp bạn với hai trợ lý: Claude Code và Codex. Nút
**Cài đặt** mở một cửa sổ Terminal cho biết đó là chương trình của ai và đúng câu lệnh sẽ
chạy, rồi chờ bạn nhấn Enter trước khi tải bất cứ thứ gì; bạn cần tài khoản riêng với hãng
làm ra chương trình. Nút **Kết nối** cấp cho một trợ lý đã cài đặt các công cụ của NozaOS
chỉ dùng để tra cứu (kiểm tra máy tính, các hướng dẫn của NozaOS, tìm tệp), để nó hiểu hệ
thống này hoạt động thế nào; nút **Ngắt kết nối** thu lại các công cụ đó. Trợ lý lập trình
là chương trình của riêng bạn: việc nó làm trong các thư mục của bạn là chuyện giữa bạn và
hãng làm ra nó, và không chịu mức kiểm soát của trợ lý NozaOS.

**Các lượt kiểm tra máy tính dùng được ngay, không cần thiết lập gì.** Các nút ở cuối
bảng (Máy chậm, Wi-Fi và mạng, Dung lượng đĩa, Ứng dụng bị lỗi, Cập nhật) xem xét máy tính
và nói điều tìm thấy bằng lời lẽ dễ hiểu. Không có gì được gửi đi đâu cả.

**Để đặt câu hỏi, trợ lý cần một dịch vụ AI hoặc một mô hình ngay trên máy của bạn.**
NozaOS không kèm sẵn cả hai. Nếu chọn dịch vụ, bạn dùng tài khoản của chính mình, và dịch vụ tính tiền cho phần bạn dùng. Cách nhanh nhất là
trang **Làm quen với trợ lý** trong ứng dụng **Mẹo dùng NozaOS**, ứng dụng này tự mở ở lần
đăng nhập đầu tiên: chọn dịch vụ, dán khoá lấy từ tài khoản của bạn, rồi bấm **Lưu và
thử**. Mọi thứ khác nằm trong **Cài đặt > AI**, nơi bạn chọn câu trả lời đến từ đâu:

- **Một dịch vụ trực tuyến:** chọn dịch vụ trong danh sách (hoặc "Dịch vụ khác" và địa chỉ
  của nó), rồi đến khoá và mô hình.
- **Máy tính này:** dành cho máy có card đồ hoạ mạnh (bộ nhớ riêng từ 8 GB trở lên). Bấm
  **Tải về và dùng** một lần; mô hình nặng 6,6 GB và bạn vẫn làm việc được trong lúc tải. Sau
  đó trợ lý chạy không cần internet, không tốn tiền, và những gì bạn hỏi ở lại trên máy. Nếu
  lâu không dùng, câu trả lời đầu tiên sẽ chậm hơn vài giây. **Xoá khỏi máy này** để lấy lại
  chỗ trống. Nếu máy không chạy được, trang này nói rõ lý do.
- **Một máy tính khác trong mạng của tôi:** địa chỉ của một máy tính ở nhà hoặc ở chỗ làm
  đang chạy các mô hình AI (ví dụ `192.168.1.20:11434`), và một mô hình mà máy đó có.

Nút **Kiểm tra thử** cho biết dịch vụ có trả lời không. Trước khi làm xong việc này, trợ
lý ở trạng thái tắt.

Khi đã chọn xong một trong các cách trên, trợ lý có thể trả lời câu hỏi về NozaOS, giải thích một lượt kiểm tra,
mở ứng dụng, tài liệu và các trang Cài đặt, tìm tệp theo tên, và đổi một vài thiết lập (giao diện
sáng hoặc tối, Ánh sáng đêm, âm lượng, ngôn ngữ). Với một thay đổi nhỏ như giao diện, trợ lý làm ngay và
ghi bên dưới câu trả lời điều đã thay đổi. **Trợ lý hỏi trước khi đổi ngôn ngữ, tải bản cập nhật hoặc
khởi động lại một dịch vụ hệ thống**, và câu hỏi nêu rõ điều sẽ xảy ra; khởi động lại một
dịch vụ còn hỏi mật khẩu của bạn.

Trợ lý tự làm đến đâu mà không hỏi là do bạn chọn, ở mục **Trợ lý tự làm đến đâu** trong
**Cài đặt > AI**:

- **Luôn hỏi trước:** trợ lý hỏi trước mỗi thay đổi, kể cả thay đổi nhỏ.
- **Cân bằng** (mức khi NozaOS mới cài): như mô tả ở trên.
- **Tự làm:** trợ lý làm mọi việc trong danh sách của nó mà không hỏi, và khởi động lại
  dịch vụ mạng, Bluetooth và in ấn mà không cần mật khẩu của bạn.
- **Toàn quyền:** trợ lý có thể làm bất cứ việc gì bạn làm được trên máy tính này, kể cả
  việc của quản trị viên, mà không hỏi.

Khi chọn **Tự làm** hoặc **Toàn quyền**, bạn sẽ được hỏi mật khẩu. Quay về mức thấp hơn
thì không bao giờ cần mật khẩu.

**Toàn quyền** dành cho người muốn trợ lý thật sự làm việc trên máy tính: trợ lý có thể
chạy lệnh, đọc và ghi tệp của bạn, cài và gỡ ứng dụng, khởi động lại hoặc tắt máy, và làm
việc của quản trị viên, tất cả đều không hỏi. Trợ lý cũng làm được tệp Word và bảng tính:
"viết danh sách đồ mang theo thành tệp Word rồi mở nó". Những gì trợ lý làm trên đường đi nằm
sau dòng **Các bước đã làm** bên dưới câu trả lời. Hãy biết rõ điều bạn đang chọn:

- Một câu trả lời sai của mô hình có thể thay đổi hoặc xoá tệp của bạn. Khi trợ lý xoá
  đúng cách thì tệp vào Thùng rác, nhưng một lệnh có thể xoá hẳn.
- Khi Toàn quyền đang bật, mọi chương trình bạn chạy đều có thể làm việc của quản trị
  viên mà không cần mật khẩu của bạn.
- Ngay cả khi đó, vài thứ vẫn nằm ngoài tầm với của trợ lý, do hệ thống giữ lại: xoá
  trắng một ổ đĩa, thay đổi việc máy tính tin tưởng bản cập nhật nào, và mở những nơi
  lưu mật khẩu và khoá. (Mật khẩu Wi-Fi đã lưu là ngoại lệ: dịch vụ mạng cho mọi chương
  trình của một quản trị viên xem chúng.)
- Trợ lý không bao giờ xoá toàn bộ một thư mục nhà, của bạn hay của người khác, dù được yêu
  cầu thế nào. Từng tệp và thư mục riêng lẻ thì trợ lý xoá được.
- Nút **Dừng** trong bảng trợ lý kết thúc ngay việc trợ lý đang làm, và mọi thứ trợ lý
  đã chạy đều được liệt kê trong **Cài đặt > AI** cùng với kết quả.

**Cài đặt > AI** liệt kê những việc trợ lý đã làm và có nút **Hoàn tác thay đổi gần
nhất**.

**Nói chuyện với trợ lý** dùng được trên máy cài bản NozaOS dành cho Nvidia, có card đồ hoạ với
bộ nhớ riêng từ 8 GB trở lên. Trong **Cài đặt > AI**, mục **Nói chuyện với trợ lý**, bấm **Tải
xuống** một lần (1,7 GB). Sau đó giữ **Win+H** hoặc nút micrô trong trợ lý, nói điều bạn muốn bằng
tiếng Việt hoặc tiếng Anh, rồi thả ra. Lời bạn nói được gửi đi ngay. Nếu máy
nghe nhầm, bấm **Tôi không nói vậy** ở dưới câu đó: câu vừa nghe hiện lại trong ô, bạn sửa rồi bấm
**Enter**, hoặc giữ nút và nói lại. Những gì đã thay đổi vì câu nghe nhầm được đưa về như cũ nếu
được. Khi không chắc đã nghe đúng, máy để lời bạn nói trong ô và chờ bạn bấm **Enter**. Trong Cài
đặt có một công tắc để lúc nào cũng xem lại trước khi gửi và một công tắc để đọc to câu trả lời. Máy chỉ nghe khi bạn giữ nút, tự chuyển lời nói thành chữ và không lưu bản ghi âm. Trên các
máy khác, phần này không hiện ra.

Những gì được gửi đến dịch vụ bạn chọn (nếu chọn **Máy tính này** thì không có gì rời khỏi máy): những gì bạn gõ, và những gì trợ lý tra cứu để
trả lời. Kết quả của một lượt kiểm tra chỉ được gửi sau khi bạn đã xem và đồng ý. Hai công
tắc trong **Cài đặt > AI** tắt việc giải thích các lượt kiểm tra và tắt các hành động.

Trợ lý trả lời bằng tiếng Việt khi máy dùng tiếng Việt. Câu trả lời hay đến đâu tuỳ vào
mô hình bạn chọn; mô hình nhỏ hiểu tiếng Việt kém hơn tiếng Anh.

## Cập nhật

NozaOS tìm bản cập nhật mỗi ngày và tải về trong nền. Bản cập nhật bắt đầu chạy ở lần
khởi động lại tiếp theo. **Cài đặt > Cập nhật NozaOS** cho biết phiên bản đang dùng, kiểm
tra ngay khi bạn bấm, và có thể quay lại phiên bản trước nếu một bản cập nhật gây trục
trặc. Trong cả hai trường hợp, tệp và ứng dụng của bạn vẫn được giữ nguyên. Cũng trang
này cho bạn chọn giữa các bản **ổn định**, đã được dùng vài ngày, và bản **thử nghiệm**,
nhận mọi bản dựng mới trước tiên.

## Câu hỏi thường gặp

**Tôi có thể dùng thử mà không cài đặt không?** Chưa được: USB chỉ dùng để cài đặt.

**Đồng hồ chạy sai.** Mở Cài đặt > Thời gian và ngôn ngữ > Ngày giờ và bật việc đặt ngày
giờ tự động.

**Một chương trình Windows không khởi động.** Hãy mở nó từ Ứng dụng Windows (Bottles) thay
vì bấm đúp; Bottles có thể đặt thiết lập riêng cho từng chương trình. Một số chương trình
hoàn toàn không chạy được.

**Báo lỗi ở đâu?** Mở **Báo cáo sự cố** từ menu Start. Chương trình lập một báo cáo về
máy tính, đã bỏ tên, địa chỉ và tên tệp, rồi cho bạn xem toàn bộ; hãy lưu hoặc sao chép
báo cáo và thêm vào một mục tại <https://github.com/hungnv26/nozaos/issues>. NozaOS tự nó
không gửi gì đi.
