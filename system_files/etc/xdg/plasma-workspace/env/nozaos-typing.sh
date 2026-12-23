# Read by the desktop when someone logs in.
#
# When the account types through Fcitx (Vietnamese typing, see
# /usr/libexec/nozaos-user-updates), older programs that still draw through
# X11, Windows programs under Wine among them, have to be told where to find
# it. Programs that use Wayland need nothing.
case "$(kreadconfig6 --file kwinrc --group Wayland --key InputMethod 2> /dev/null)" in
    *fcitx*) export XMODIFIERS="@im=fcitx" ;;
esac
