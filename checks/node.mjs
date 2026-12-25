// What Node's YouTube libraries bring home from this machine: node checks/node.mjs found/node-1.json
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname } from "node:path";
const require = createRequire(import.meta.url);

const VIDEOS = JSON.parse(readFileSync(new URL("../videos.json", import.meta.url), "utf8"));
const link = (id) => `https://www.youtube.com/watch?v=${id}`;
const versionOf = (name) => JSON.parse(readFileSync(new URL(`../node_modules/${name}/package.json`, import.meta.url), "utf8")).version;

/** Resolves once the stream has given its first 200 KB (or ended with fewer), and rejects with what stopped it. */
const begins = async (stream) => {
  let bytes = 0;
  for await (const chunk of stream) if ((bytes += chunk.length) >= 200_000) break;
  if (!bytes) throw new Error("an empty file");
};
const lines = (found) => {
  if (!found?.length) throw new Error("no lines");
};

const CHECKS = [
  ["ytdl-core", "file", async () => {
    const ytdl = require("ytdl-core");
    return (id) => begins(ytdl(link(id)));
  }],
  ["@distube/ytdl-core", "file", async () => {
    const { Ytdl } = await import("@distube/ytdl-core");
    const yt = new Ytdl();
    return async (id) => begins(yt.download(await yt.getInfo(link(id)), {}));
  }],
  ["youtubei.js", "file", async () => {
    const { Innertube, Platform, Log } = await import("youtubei.js");
    Log.setLevel(Log.Level.NONE);
    // Its guide asks for a JavaScript runner of one's own, which reads the addresses of the files.
    Platform.shim.eval = async (data) => new Function(data.output)();
    const yt = await Innertube.create();
    return async (id) => {
      let refused;
      for (const client of [undefined, "ANDROID_VR", "IOS", "TV", "MWEB"]) { // as five of YouTube's apps, until one is let in
        try {
          return await begins(await yt.download(id, { type: "video", quality: "best", format: "any", ...(client ? { client } : {}) }));
        } catch (error) {
          refused ??= error;
        }
      }
      throw refused;
    };
  }],
  ["youtube-dl-exec", "file", async () => {
    const { YOUTUBE_DL_PATH } = require("youtube-dl-exec/src/constants");
    return (id) => new Promise((resolve, reject) => {
      const child = spawn(YOUTUBE_DL_PATH, [link(id), "-f", "b/bv*", "-o", "-", "--no-warnings", "--js-runtimes", "node"]);
      let said = "";
      child.stderr.on("data", (d) => (said += d));
      begins(child.stdout).then(resolve, () => setTimeout(() => reject(new Error(said.split("\n").filter((l) => l.startsWith("ERROR")).join(" ") || "an empty file")), 500))
        .finally(() => child.kill());
    });
  }],
  ["youtube-transcript", "transcript", async () => {
    const { YoutubeTranscript } = await import("youtube-transcript");
    return async (id) => lines(await YoutubeTranscript.fetchTranscript(id));
  }],
  ["youtube-transcript-plus", "transcript", async () => {
    const { fetchTranscript } = await import("youtube-transcript-plus");
    return async (id) => lines(await fetchTranscript(id));
  }],
  ["youtube-caption-extractor", "transcript", async () => {
    const { getSubtitles } = await import("youtube-caption-extractor");
    return async (id) => lines(await getSubtitles({ videoID: id }));
  }],
];

const soon = (promise) => Promise.race([promise, new Promise((_, no) => setTimeout(() => no(new Error("no answer in time")), 90_000).unref())]);
process.on("uncaughtException", (e) => console.log("uncaught:", String(e.message).slice(0, 200)));
process.on("unhandledRejection", (e) => console.log("unhandled:", String(e?.message).slice(0, 200)));
const rows = [];
for (const [library, kind, load] of CHECKS) {
  const answers = {};
  let get;
  try {
    get = await load();
  } catch (e) {
    get = () => Promise.reject(new Error(`does not start: ${e.message}`));
  }
  for (const id of VIDEOS) { // one after another, as gently as can be
    answers[id] = await soon(get(id)).then(() => "arrived", (e) => `${e?.name || "Error"}: ${String(e?.message || e).replace(/\s+/g, " ").slice(0, 300)}`);
  }
  rows.push({ library, language: "Node", version: versionOf(library), kind, answers });
  console.log(library, rows.at(-1).version, Object.values(answers).filter((a) => a === "arrived").length, "of", VIDEOS.length, JSON.stringify(answers));
}
mkdirSync(dirname(process.argv[2]), { recursive: true });
writeFileSync(process.argv[2], JSON.stringify(rows, null, 1));
process.exit(0);
