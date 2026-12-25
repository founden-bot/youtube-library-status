// What Go's YouTube library brings home from this machine: go run . ../../found/go-1.json
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"runtime/debug"
	"strings"
	"time"

	"github.com/kkdai/youtube/v2"
)

func begins(stream io.ReadCloser, err error) error {
	if err != nil {
		return err
	}
	defer stream.Close()
	n, err := io.CopyN(io.Discard, stream, 200_000)
	if n > 0 {
		return nil
	}
	if err == nil || errors.Is(err, io.EOF) {
		err = errors.New("an empty file")
	}
	return err
}

// The lines of its README, and where a video has no file with sound, whichever file is listed first.
func get(ctx context.Context, id string) error {
	client := youtube.Client{}
	video, err := client.GetVideoContext(ctx, id)
	if err != nil {
		return err
	}
	formats := video.Formats.WithAudioChannels()
	if len(formats) == 0 {
		formats = video.Formats
	}
	if len(formats) == 0 {
		return errors.New("no format")
	}
	stream, _, err := client.GetStreamContext(ctx, video, &formats[0])
	return begins(stream, err)
}

func main() {
	var videos []string
	list, err := os.ReadFile("../../videos.json")
	if err == nil {
		err = json.Unmarshal(list, &videos)
	}
	if err != nil {
		panic(err)
	}
	version, arrived, answers := "", 0, map[string]string{}
	if info, ok := debug.ReadBuildInfo(); ok {
		for _, one := range info.Deps {
			if one.Path == "github.com/kkdai/youtube/v2" {
				version = strings.TrimPrefix(one.Version, "v")
			}
		}
	}
	for _, id := range videos { // one after another, as gently as can be
		ctx, stop := context.WithTimeout(context.Background(), 90*time.Second)
		if err := get(ctx, id); err == nil {
			answers[id] = "arrived"
			arrived++
		} else {
			answers[id] = fmt.Sprintf("%.300s", strings.Join(strings.Fields(err.Error()), " "))
		}
		stop()
	}
	found, _ := json.MarshalIndent([]map[string]any{{"library": "kkdai/youtube", "language": "Go", "version": version, "kind": "file", "answers": answers}}, "", " ")
	fmt.Println(arrived, "of", len(videos), string(found))
	_ = os.MkdirAll(filepath.Dir(os.Args[1]), 0o755)
	if err := os.WriteFile(os.Args[1], found, 0o644); err != nil {
		panic(err)
	}
}
