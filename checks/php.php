<?php

/**
 * What a PHP YouTube library brings home from this machine: php checks/php.php athlon1600/youtube-downloader found/php-1.json
 * athlon1600/youtube-downloader and its copy that is still kept up, kclauhk/youtube-downloader, use the same class names, so each is
 * asked on a machine of its own.
 */

declare(strict_types=1);

error_reporting(E_ALL & ~E_DEPRECATED);
[, $library, $target] = $argv;
$videos = json_decode((string) file_get_contents(__DIR__ . '/../videos.json'), true);
$answers = array_fill_keys($videos, 'does not start');
$version = '';

/** Written when the program ends, however it ends: a library that stops PHP itself has an answer too. */
register_shutdown_function(function () use (&$answers, &$version, $library, $target): void {
    if ($fatal = error_get_last()) {
        foreach ($answers as $video => $answer) {
            $answers[$video] = $answer === 'does not start' ? 'does not start: ' . mb_substr((string) preg_replace('/\s+/', ' ', $fatal['message']), 0, 300) : $answer;
        }
    }
    $arrived = count(array_keys($answers, 'arrived', true));
    echo "{$library} {$version} {$arrived} of ", count($answers), ' ', json_encode($answers, JSON_UNESCAPED_SLASHES), "\n";
    @mkdir(dirname($target), 0777, true);
    file_put_contents($target, json_encode([['library' => $library, 'language' => 'PHP', 'version' => $version, 'kind' => 'file', 'answers' => $answers]],
        JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
});
chdir(__DIR__ . '/..');
require 'vendor/autoload.php';
$version = ltrim((string) Composer\InstalledVersions::getPrettyVersion($library), 'v');

/** Reads the first 200 KB of a file, or says why there are none. */
function begins(?string $url): void
{
    if (!$url) {
        throw new RuntimeException('no address for a file');
    }
    $size = 0;
    $curl = curl_init($url);
    curl_setopt_array($curl, [CURLOPT_FOLLOWLOCATION => true, CURLOPT_FAILONERROR => true, CURLOPT_TIMEOUT => 60,
        CURLOPT_WRITEFUNCTION => function ($curl, string $part) use (&$size): int {
            $size += strlen($part);

            return $size >= 200_000 ? -1 : strlen($part);
        }]);
    curl_exec($curl);
    if (!$size) {
        throw new RuntimeException(curl_error($curl) ?: 'an empty file');
    }
}

foreach ($videos as $video) {
    try {
        $links = (new YouTube\YouTubeDownloader())->getDownloadLinks("https://www.youtube.com/watch?v={$video}");
        begins(($links->getFirstCombinedFormat() ?: (array_values($links->getVideoFormats())[0] ?? null))?->url);
        $answers[$video] = 'arrived';
    } catch (Throwable $why) {
        $answers[$video] = (new ReflectionClass($why))->getShortName() . ': ' . mb_substr((string) preg_replace('/\s+/', ' ', $why->getMessage()), 0, 300);
    }
}
