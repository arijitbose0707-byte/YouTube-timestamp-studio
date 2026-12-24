# ⏱️ YouTube Timestamp Studio

An AI-assisted YouTube chapter and highlight generator. It uses **NVIDIA NIM** to analyze a timestamped transcript and identify meaningful topic changes for tutorials, podcasts, interviews, gaming videos, vlogs, documentaries, reviews, news, sports, cooking, lectures, and more.

## Features

- Detects the likely video format from the transcript, or lets you choose it.
- Generates YouTube chapters, standout highlights, or both.
- Uses chunk overlap to preserve context near transcript boundaries.
- Removes many duplicate entries and exports plain-text timestamp lists.
- Supports three transcript sources:
  1. Best-effort retrieval of YouTube captions.
  2. Upload of timestamped `.srt` or `.vtt` subtitle files.
  3. Pasting a timestamped transcript such as `[00:01:23] Spoken words`.
- Adds clickable YouTube timestamp links when a video URL is provided.

## Important: YouTube caption availability

The app's direct caption-fetching option uses `youtube-transcript-api`. YouTube may block requests from cloud-hosting IP addresses, including shared cloud environments. This is separate from NVIDIA authentication: transcript retrieval happens **before** the AI model is called.

When direct retrieval is blocked, choose **Upload SRT/VTT transcript** or **Paste timestamped transcript**. The transcript must contain timecodes; ordinary un-timestamped text cannot produce reliable exact timestamps.

The app analyzes spoken transcript content. It cannot reliably identify visual-only scene changes, silent demonstrations, or events that are not represented in the transcript.

## Run locally

1. Install Python 3.10 or newer.
2. Clone or download this repository.
3. Open a terminal in the project folder.
4. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Start the app:

   ```bash
   streamlit run timestamp_app.py
   ```

6. Enter your NVIDIA API key in the app's sidebar, choose a model ID, provide a YouTube URL or timestamped transcript, and generate timestamps.

## NVIDIA configuration

The app uses NVIDIA's OpenAI-compatible endpoint:

- Base URL: `https://integrate.api.nvidia.com/v1`
- Chat endpoint: `/chat/completions`
- Default model: `nvidia/llama-3.3-nemotron-super-49b-v1.5`

Model availability can change. Check the [NVIDIA NIM LLM API model list](https://docs.api.nvidia.com/nim/reference/llm-apis) for currently available model IDs.

Enter your NVIDIA API key in the app's password field. **Never paste the key into Python source code, README files, GitHub commits, screenshots, or public issue reports.** If a key is accidentally published, revoke it and create a replacement.

## Deploy on Streamlit Community Cloud

1. Push `timestamp_app.py`, `requirements.txt`, `README.md`, and `.gitignore` to the root of a GitHub repository.
2. Open [Streamlit Community Cloud](https://share.streamlit.io/).
3. Create an app and select your repository and branch.
4. Set **Main file path** to `timestamp_app.py`.
5. Deploy.

The public app asks each visitor to provide their own NVIDIA API key. Do not commit API keys or `secrets.toml` to GitHub.

## YouTube chapter notes

For YouTube to interpret a list as chapters, the first timestamp must be `00:00`, there must be at least three timestamps, and each chapter must be at least 10 seconds long. Review the generated output before publishing.

## Troubleshooting

- **YouTube is blocking requests from your IP:** switch to an SRT/VTT upload or paste a timestamped transcript. This is a transcript-source issue, not an NVIDIA API-key issue.
- **NVIDIA authentication or permission error:** confirm the key is valid and active, and that the selected model is available to your account.
- **Model not found:** choose a current model ID from NVIDIA's model list.
- **No transcript file:** an ordinary text document without timestamps is not enough for accurate timestamp generation.

## License

Add a license file before accepting contributions or redistributing the project. Choose a license that matches how you want others to use the code.
