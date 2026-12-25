// What .NET's YouTube library brings home from this machine: dotnet run -- ../../found/dotnet-1.json
using System.Text.Encodings.Web;
using System.Text.Json;
using YoutubeExplode;
using YoutubeExplode.Videos.Streams;

var videos = JsonSerializer.Deserialize<string[]>(File.ReadAllText("../../videos.json"))!;

// The lines of its README: the stream with picture and sound, or where a video has none, its picture and its sound apart, which its
// Converter package joins with FFmpeg.
static async Task Get(string id, CancellationToken stop)
{
    using var youtube = new YoutubeClient();
    var manifest = await youtube.Videos.Streams.GetManifestAsync(id, stop);
    IStreamInfo?[] streams = manifest.GetMuxedStreams().TryGetWithHighestVideoQuality() is { } whole
        ? [whole]
        : [manifest.GetVideoOnlyStreams().TryGetWithHighestVideoQuality(), manifest.GetAudioOnlyStreams().TryGetWithHighestBitrate()];
    foreach (var stream in streams)
    {
        await using var file = await youtube.Videos.Streams.GetAsync(stream ?? throw new InvalidDataException("no picture or no sound"), stop);
        if (await file.ReadAtLeastAsync(new byte[200_000], 200_000, throwOnEndOfStream: false, stop) == 0)
            throw new InvalidDataException("an empty file");
    }
}

var answers = new Dictionary<string, string>();
foreach (var id in videos) // one after another, as gently as can be
{
    using var limit = new CancellationTokenSource(TimeSpan.FromSeconds(90));
    try
    {
        await Get(id, limit.Token);
        answers[id] = "arrived";
    }
    catch (Exception e)
    {
        var said = $"{e.GetType().Name}: {string.Join(' ', e.Message.Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries))}";
        answers[id] = said.Length > 300 ? said[..300] : said;
    }
}
var version = typeof(YoutubeClient).Assembly.GetName().Version!.ToString(3);
var found = JsonSerializer.Serialize(new[] { new { library = "YoutubeExplode", language = ".NET", version, kind = "file", answers } },
    new JsonSerializerOptions { WriteIndented = true, Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping });
Console.WriteLine($"{answers.Values.Count(a => a == "arrived")} of {videos.Length} {found}");
Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(args[0]))!);
File.WriteAllText(args[0], found);
