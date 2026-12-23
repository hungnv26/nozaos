// Which site an address belongs to. chat.zalo.me and id.zalo.me are both
// "zalo.me"; a.example.com.vn and b.example.com.vn are both "example.com.vn".
// Used only to decide whether a link opens here or in the browser; it is not
// a security boundary (the web engine keeps its own, stricter, rules).
#pragma once

#include <QString>

class QUrl;

// The site of a host name, in lower case. A host with no site of its own
// (an IP address, "localhost") is its own site.
QString siteOfHost(const QString &host);
QString siteOf(const QUrl &url);
