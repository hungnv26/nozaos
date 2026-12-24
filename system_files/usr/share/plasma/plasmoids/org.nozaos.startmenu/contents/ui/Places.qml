/*
    The places that can stand beside the power button: their names, pictures
    and where they are.
*/
import QtQuick
import QtCore

QtObject {
    readonly property var all: ({
        documents: { name: i18n("Documents"), icon: "folder-documents-symbolic", url: StandardPaths.writableLocation(StandardPaths.DocumentsLocation) },
        downloads: { name: i18n("Downloads"), icon: "folder-download-symbolic", url: StandardPaths.writableLocation(StandardPaths.DownloadLocation) },
        pictures: { name: i18n("Pictures"), icon: "folder-pictures-symbolic", url: StandardPaths.writableLocation(StandardPaths.PicturesLocation) },
        music: { name: i18n("Music"), icon: "folder-music-symbolic", url: StandardPaths.writableLocation(StandardPaths.MusicLocation) },
        videos: { name: i18n("Videos"), icon: "folder-videos-symbolic", url: StandardPaths.writableLocation(StandardPaths.MoviesLocation) },
        settings: { name: i18n("Settings"), icon: "configure", url: "" }
    })
}
