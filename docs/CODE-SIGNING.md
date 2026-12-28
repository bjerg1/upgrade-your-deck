# Code signing policy

**Status: planned, not active yet.** The releases are not signed so far. See [the Windows warning](WINDOWS-WARNING.md).

Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by [SignPath Foundation](https://signpath.org).

## Who does what

| Role | Who |
|---|---|
| Authors, may change the code | [fourfourdev](https://github.com/fourfourdev) |
| Reviewers, check every change from outside | [fourfourdev](https://github.com/fourfourdev) |
| Approvers, release each signature by hand | [fourfourdev](https://github.com/fourfourdev) |

Only files that are built from this repository are signed. Drivers and firmware are not part of the package. The package contains three unchanged files of Microsoft WebView2 (`player/third_party/webview2`), which Microsoft has signed itself.

## Privacy

This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it.

The deck screens are web pages that the program serves on your own computer (`127.0.0.1`). Your music, your stick and your settings stay there. The start window is drawn by Microsoft WebView2, a part of Windows, and only loads files from the program folder.
