# YouTube Timestamp Studio

Turns a video's transcript into YouTube chapters and highlight timestamps. It is a Streamlit app that uses a model hosted on NVIDIA NIM.

**No API key needed to use it.** Open the deployed app, add your video or transcript, and generate. The app owner's key is stored privately in Streamlit.

## What it does

- Takes a transcript from YouTube captions, an uploaded `.srt`/`.vtt` file, or pasted text.
- Produces chapters, highlights (with start and end times), or both.
- Gives you copyable lists, `.txt` downloads, and clickable links if you entered a video URL.

It reads only the transcript, so it misses anything that is shown but not said. It does not download or cut video.

## Running your own copy

This section is only for hosting or developing the app. You need Python 3.10 or newer and your own NVIDIA API key.

```bash
git clone https://github.com/arijitbose0707-byte/YouTube-timestamp-studio
cd YouTube-timestamp-studio
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml`:

```toml
NVIDIA_API_KEY = "your-key"
# Optional: use a different model
# NVIDIA_MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"
```

The key can also be set as the `NVIDIA_API_KEY` environment variable. Then run:

```bash
streamlit run timestamp_app.py
```

## Pasted transcript format

Each line needs the time and the words together:

```
00:00 Welcome to the lecture
01:23 First, the definition
1:02:10 Questions
```

If the time and text are on separate lines (as can happen when copying from YouTube), join them first.

## Deploying on Streamlit Community Cloud

Deploy `timestamp_app.py` and add `NVIDIA_API_KEY` under the app's Secrets.

- **All visitors share the owner's NVIDIA quota.** There is no login or rate limit.
- **YouTube often blocks caption requests from cloud servers.** If that happens, upload or paste the transcript.

## Before you publish chapters

YouTube requires the list to start at 0:00, have at least three timestamps, and keep each chapter at least 10 seconds long. The app does not guarantee three, so check the output.
