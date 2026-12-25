# Which YouTube libraries still work

Every day this repository installs the newest version of the libraries people use to get YouTube videos and transcripts, asks each for the
same eight public videos on three cloud machines, and writes down what came. Free from start to end, and nothing in the tables is edited by
hand. A library's name leads to its own page: what to do on your computer, and what on a server.

<!-- results -->
<!-- /results -->

"At home" was measured by hand on 23 and 24 December 2026, from an ordinary home connection. Every day so far is in
[history.csv](history.csv), the newest as data in [status.json](status.json), and each machine's own answers in
[the runs](https://github.com/founden-bot/youtube-library-status/actions/workflows/daily.yml).

## It works on my computer and not on my server

That is the most common reason to end up here. YouTube looks at the address a request comes from. The addresses of AWS, Google Cloud, Azure,
Vercel, Railway and other clouds are known, and YouTube refuses them for most videos. Every library names it differently:

| What you see | Who says it |
|---|---|
| `Sign in to confirm you're not a bot` | yt-dlp, youtube-dl-exec, pytubefix, YoutubeExplode, kkdai/youtube |
| `Video is login required`, `Streaming data not available` | youtubei.js |
| `HTTP Error 404: Not Found` | pytube |
| `RequestBlocked`, `IpBlocked` | youtube-transcript-api |
| `Transcript is disabled on this video` (it is not) | youtube-transcript |
| `Status code: 410` or `403` | ytdl-core |

A newer version of the library does not change your server's address. What does:

- **A computer at home** that does the downloads, or is the proxy your server uses. Free, and as reliable as that computer.
- **A residential proxy**, at about $4 to $8 per GB. Good for many small files.
- **An API that fetches the video for you.** We make one, so read this as its maker's word. For each library above there is a package with the
  same calls: you change one line, YouTube is asked first where the library works at all, and what it refuses comes through
  [Suprsonic](https://suprsonic.ai/apis/video-download?utm_source=youtube-library-status&utm_medium=readme). A video is 3 credits whatever its
  length, a transcript 1, and 500 credits are $9 once.

| You use | Package with the same calls |
|---|---|
| yt-dlp | [yt-dlp-suprsonic](https://suprsonic.ai/integrations/yt-dlp?utm_source=youtube-library-status&utm_medium=readme) (a plugin) |
| pytube, pytubefix | [pytube-suprsonic](https://suprsonic.ai/integrations/pytube?utm_source=youtube-library-status&utm_medium=readme) |
| ytdl-core, @distube/ytdl-core | [ytdl-core-suprsonic](https://suprsonic.ai/integrations/ytdl-core?utm_source=youtube-library-status&utm_medium=readme) |
| youtubei.js | [youtubei.js-suprsonic](https://suprsonic.ai/integrations/youtubei-js?utm_source=youtube-library-status&utm_medium=readme) |
| youtube-dl-exec, yt-dlp-wrap, ytdlp-nodejs | [youtube-dl-exec-suprsonic](https://suprsonic.ai/integrations/youtube-dl-exec?utm_source=youtube-library-status&utm_medium=readme) |
| youtube-transcript-api | [youtube-transcript-api-suprsonic](https://suprsonic.ai/integrations/youtube-transcript-api?utm_source=youtube-library-status&utm_medium=readme) |
| youtube-transcript, youtube-transcript-plus | [youtube-transcript-suprsonic](https://suprsonic.ai/integrations/youtube-transcript?utm_source=youtube-library-status&utm_medium=readme) |
| PHP and Laravel | [suprsonic/youtube-downloader](https://suprsonic.ai/integrations/php?utm_source=youtube-library-status&utm_medium=readme) |
| Go | [suprsonic.ai/go/youtube](https://suprsonic.ai/integrations/go?utm_source=youtube-library-status&utm_medium=readme) |
| C# and ASP.NET Core | [Suprsonic.YoutubeDownloader](https://suprsonic.ai/integrations/dotnet?utm_source=youtube-library-status&utm_medium=readme) |

## How it is measured

- **A video counts when its file begins**: the first 200 KB are in, or for yt-dlp and youtube-dl its own `--test` download. A transcript counts when
  it has lines.
- **With the lines of each library's own README.** Where a library has several ways to ask, it gets several tries, and one that works counts.
- **The eight videos** run from 19 seconds to 15 minutes, and from 23 views to more than a billion. They are in [videos.json](videos.json).
- **One video after another**, as gently as can be. Every library is installed fresh that day.
- **The machines are GitHub's**, with addresses of the large clouds. Another server can be a little better or worse.
- A library that brings at least one video works: what is missing then is refused by YouTube.

Is a library missing, or measured unfairly? [Say so](https://github.com/founden-bot/youtube-library-status/issues), with the lines it should be
asked with. Each check is one short file in [checks](checks).

Download only what you have the right to. Not affiliated with YouTube or with any library named here. Made by
[Suprsonic](https://suprsonic.ai/?utm_source=youtube-library-status&utm_medium=readme). MIT license.
