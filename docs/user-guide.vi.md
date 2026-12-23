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
2. Ở màn hình tổng quan, mở mục chọn nơi cài đặt (**Installation Destination**), chọn ổ
   đĩa và xác nhận. Đây là bước xoá ổ đĩa.
3. Mở mục tạo người dùng (**User Creation**), nhập tên và mật khẩu của bạn. Chỉnh múi
   giờ nếu chưa đúng.
4. Bấm nút bắt đầu cài đặt (**Begin Installation**) và chờ. Khởi động lại khi được báo,
   và rút USB ra.

Nếu bạn bỏ qua bước tạo tài khoản, NozaOS sẽ hỏi ở lần khởi động đầu tiên.

## 5. Những bước đầu tiên

- **Menu Bắt đầu:** nút ở giữa thanh tác vụ, hoặc phím Windows.
- **Tệp:** Win+E. **Cài đặt:** Win+I. **Trình quản lý tác vụ:** Ctrl+Shift+Esc.
  **Chạy và tìm kiếm:** Win+R hoặc Win+S. **Mọi cửa sổ đang mở:** Win+Tab.
- **Máy tính này** trên bàn làm việc hiện các thư mục và ổ đĩa của bạn.
- **Mẹo dùng NozaOS** trên bàn làm việc cho biết thứ gì nằm ở đâu.
- **Cửa hàng** dùng để cài ứng dụng. Vài phút sau lần khởi động đầu tiên, NozaOS tự bắt
  đầu cài LibreOffice (tệp Word, Excel và PowerPoint), Thunderbird (thư điện tử) và
  Bottles (ứng dụng Windows), tổng cộng khoảng 1,7 GB; chúng hiện trong menu Bắt đầu khi
  đã sẵn sàng.

## Tiếng Việt

- **Cả máy tính dùng tiếng Việt:** chọn Tiếng Việt ở bước đầu của trình cài đặt. Màn
  hình đăng nhập, bàn làm việc và các ứng dụng của NozaOS sẽ dùng tiếng Việt.
- **Đổi một tài khoản sang tiếng Việt về sau:** Cài đặt > Thời gian và ngôn ngữ > Vùng &
  ngôn ngữ, chọn ngôn ngữ, rồi đăng xuất và đăng nhập lại. Màn hình đăng nhập vẫn theo
  ngôn ngữ của máy tính.
- **Gõ tiếng Việt:** tài khoản dùng tiếng Việt được bật sẵn kiểu gõ Telex (Unikey) ở lần
  đăng nhập đầu tiên: gõ `tieengs Vieetj` sẽ ra "tiếng Việt". **Ctrl+Space** chuyển giữa
  gõ tiếng Việt và gõ thường. Kiểu gõ VNI và các lựa chọn khác nằm trong Cài đặt > Thời
  gian và ngôn ngữ > Cấu hình kiểu gõ, ở phần thiết lập của Unikey. Với tài khoản dùng
  tiếng Anh, bạn tự bật trong Cài đặt > Bàn phím > Bàn phím ảo: chọn Fcitx 5.
- **Phần còn là tiếng Anh:** tên của một số trang Cài đặt, và những phần của các ứng dụng
  mà nhà phát triển chưa dịch. Tên các thư mục trong thư mục nhà theo ngôn ngữ lúc tài
  khoản được tạo.

## Chương trình Windows

Bấm đúp vào tệp `.exe` hoặc `.msi` để chạy. **Ứng dụng Windows** trong menu Bắt đầu
(Bottles) cài đặt và quản lý chúng; **Cài đặt > Ứng dụng Windows** cho biết mọi thứ đã sẵn
sàng hay chưa.

Không phải chương trình Windows nào cũng chạy được. Nhiều ứng dụng và trò chơi chạy được.
Trò chơi có phần chống gian lận chạy bên trong chính Windows thì không, và một số phiên bản
mới của các bộ phần mềm văn phòng, thiết kế lớn cũng vậy. **Trò chơi** trong menu Bắt đầu
đưa bạn đến Steam, nơi chạy được phần lớn kho trò chơi Windows của mình.

## Trợ lý NozaOS

Nút hình bong bóng thoại trên thanh tác vụ, cạnh nút tìm kiếm, mở **Trợ lý NozaOS**. Phím
**Win+C** cũng vậy.

**Các lượt kiểm tra máy tính dùng được ngay, không cần thiết lập gì.** Các nút ở cuối
bảng (Máy chậm, Wi-Fi và mạng, Dung lượng đĩa, Ứng dụng bị lỗi, Cập nhật) xem xét máy tính
và nói điều tìm thấy bằng lời lẽ dễ hiểu. Không có gì được gửi đi đâu cả.

**Để đặt câu hỏi, trợ lý cần một dịch vụ AI.** NozaOS không kèm sẵn dịch vụ nào. Mở **Cài
đặt > AI** và chọn câu trả lời đến từ đâu:

- **Một dịch vụ trực tuyến:** địa chỉ, khoá và tên mô hình mà dịch vụ cấp cho bạn.
- **Một máy tính khác trong mạng của tôi:** địa chỉ của một máy tính ở nhà hoặc ở chỗ làm
  đang chạy các mô hình AI (ví dụ `192.168.1.20:11434`), và một mô hình mà máy đó có.

Nút **Kiểm tra thử** cho biết dịch vụ có trả lời không. Trước khi làm xong việc này, trợ
lý ở trạng thái tắt.

Khi đã có dịch vụ, trợ lý có thể trả lời câu hỏi về NozaOS, giải thích một lượt kiểm tra,
mở ứng dụng và các trang Cài đặt, tìm tệp theo tên, và đổi một vài thiết lập (giao diện
sáng hoặc tối, Ánh sáng đêm, âm lượng). **Trợ lý hỏi trước khi thay đổi bất cứ điều gì**,
và câu hỏi nêu rõ điều sẽ xảy ra. Khởi động lại một dịch vụ hệ thống còn hỏi mật khẩu của
bạn. **Cài đặt > AI** liệt kê những việc trợ lý đã làm và có nút **Hoàn tác thay đổi gần
nhất**.

Những gì được gửi đến dịch vụ bạn chọn: những gì bạn gõ, và những gì trợ lý tra cứu để
trả lời. Kết quả của một lượt kiểm tra chỉ được gửi sau khi bạn đã xem và đồng ý. Hai công
tắc trong **Cài đặt > AI** tắt việc giải thích các lượt kiểm tra và tắt các hành động.

Trợ lý trả lời bằng tiếng Việt khi máy dùng tiếng Việt. Câu trả lời hay đến đâu tuỳ vào
mô hình bạn chọn; mô hình nhỏ hiểu tiếng Việt kém hơn tiếng Anh.

## Cập nhật

NozaOS tìm bản cập nhật mỗi ngày và tải về trong nền. Bản cập nhật bắt đầu chạy ở lần
khởi động lại tiếp theo. **Cài đặt > Cập nhật NozaOS** cho biết phiên bản đang dùng, kiểm
tra ngay khi bạn bấm, và có thể quay lại phiên bản trước nếu một bản cập nhật gây trục
trặc. Trong cả hai trường hợp, tệp và ứng dụng của bạn vẫn được giữ nguyên.

## Câu hỏi thường gặp

**Tôi có thể dùng thử mà không cài đặt không?** Chưa được: USB chỉ dùng để cài đặt.

**Đồng hồ chạy sai.** Mở Cài đặt > Thời gian và ngôn ngữ > Ngày giờ và bật việc đặt ngày
giờ tự động.

**Một chương trình Windows không khởi động.** Hãy mở nó từ Ứng dụng Windows (Bottles) thay
vì bấm đúp; Bottles có thể đặt thiết lập riêng cho từng chương trình. Một số chương trình
hoàn toàn không chạy được.

**Báo lỗi ở đâu?** <https://github.com/hungnv26/nozaos/issues>
