# ⏱️ YouTube Timestamp Studio

Generate meaningful YouTube chapters and standout-moment timestamps with AI. YouTube Timestamp Studio analyzes a video's available transcript, identifies meaningful topic or segment changes, and creates timestamped sections you can review and paste into a YouTube description.

## 🚀 Live Demo

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://youtube-timestamp-studio.streamlit.app/)

**Try it here:** [YouTube Timestamp Studio](https://youtube-timestamp-studio.streamlit.app/)

> **Important:** This version performs transcript-based analysis. It does not watch the video or inspect its audio/video frames, so it can miss visual-only scene changes, silent demonstrations, gameplay events, and music transitions that are not described in captions.

## Features

- **Multiple video formats:** Auto-detect the likely format, or choose tutorials, podcasts, interviews, gaming, vlogs, documentaries, reviews, news, sports, cooking, lectures, music, storytelling, livestreams, and more.
- **Three output modes:** Generate chapters, standout highlights, or both.
- **Meaning-aware segmentation:** Looks for real topic and segment transitions instead of cutting the transcript into fixed time blocks.
- **Transcript language selection:** Automatically choose an available transcript or request a preferred language.
- **Long-video support:** Splits long transcripts into overlapping chunks to retain context at chunk boundaries.
- **Duplicate cleanup:** Filters repeated results around overlapping transcript chunks.
- **Clickable timestamps:** Open the YouTube video at a generated timestamp.
- **Copy-ready chapters:** Produces chapter text for a YouTube description.
- **Downloads:** Save chapters and highlights as `.txt` files.

## Requirements

- Python 3.10 or newer
- An Anthropic API key with access to the model selected in the app
- A YouTube video with an accessible transcript/captions track

## Run locally

### 1. Download or clone this repository

```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
cd YOUR-REPOSITORY
```

Replace the placeholders with your GitHub username and repository name.

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Start the app

```bash
streamlit run timestamp_app.py
```

Streamlit will print a local URL, usually `http://localhost:8501`. Open it in your browser.

### 4. Generate timestamps

1. Paste a YouTube URL.
2. Enter your Anthropic API key in the sidebar.
3. Choose **Auto-detect** or select the video type.
4. Choose **Chapters**, **Highlights**, or **Both**.
5. Select a transcript language, or leave it on **Auto**.
6. Optionally enter the video title for extra context.
7. Click **Generate timestamps**.
8. Review the results against the original video before publishing.

## Supported YouTube URL formats

The app accepts standard watch URLs, shortened URLs, Shorts, live URLs, embed URLs, and an 11-character video ID.

```text
https://www.youtube.com/watch?v=VIDEO_ID
https://youtu.be/VIDEO_ID
https://www.youtube.com/shorts/VIDEO_ID
https://www.youtube.com/live/VIDEO_ID
https://www.youtube.com/embed/VIDEO_ID
```

## AI model

The default model is configured near the top of `timestamp_app.py`:

```python
DEFAULT_MODEL = "claude-haiku-5-5"
```

You can change the model in the app's sidebar. Use a model ID currently available to your Anthropic account. Model names and availability can change; see the [Anthropic model overview](https://platform.claude.com/docs/en/models/overview) if you encounter a model-not-found error.

## Deploy on Streamlit Community Cloud

1. Upload `timestamp_app.py`, `requirements.txt`, `README.md`, and `.gitignore` to your GitHub repository.
2. Open [Streamlit Community Cloud](https://share.streamlit.io/).
3. Create a new app and connect your GitHub repository.
4. Select the branch and set **Main file path** to `timestamp_app.py`.
5. Deploy the app.
6. Open the deployed app and enter your Anthropic API key in the sidebar.

The app currently asks for the key in its sidebar. **Never commit your API key** to GitHub or paste it into the Python source file. The `.gitignore` file excludes common local secret files, but you should still check what you upload.

## Limitations and accuracy

- A video needs an accessible transcript/captions track. Some videos have captions disabled, are restricted, or do not provide the requested language.
- Automatic captions can contain recognition errors, which can affect chapter titles and timestamp accuracy.
- The app infers structure from spoken or captioned text; it does not perform visual scene recognition or analyze the audio waveform.
- It may miss silent demonstrations, visual-only transitions, instrumental sections, or events not mentioned in the transcript.
- AI-generated timestamps and titles are suggestions. Review them against the video before publishing.

## Troubleshooting

| Problem | What to check |
|---|---|
| No transcript available | Confirm that captions are available. Try another transcript language. |
| Invalid API key | Check the key in the app sidebar and confirm that it is active. |
| Model not found | Choose a model ID currently available to your Anthropic account. |
| Rate limit or API error | Check your Anthropic account limits and try again later. |
| Timestamps or titles seem wrong | Check caption quality and review the relevant moments in the original video. |

## Project structure

```text
youtube-timestamp-studio/
├── timestamp_app.py   # Main Streamlit application
├── requirements.txt   # Python dependencies
├── README.md          # Project documentation
└── .gitignore         # Keeps local files and secrets out of Git
```

## Contributing

Suggestions, bug reports, and improvements are welcome. When reporting an issue, include the error message and steps to reproduce it, but **never include your API key**.

## License

No license is included yet. Add a license only after deciding how you want others to be allowed to use, modify, and distribute this project.
