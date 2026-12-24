# ⏱️ YouTube Timestamp Studio

An AI-assisted YouTube chapter and highlight generator. It uses **NVIDIA NIM** to analyze timestamped transcripts and identify meaningful topic changes across tutorials, podcasts, interviews, gaming videos, vlogs, documentaries, reviews, news, sports, cooking, lectures, and more.

## Features

- Detects the likely video format from the transcript, or lets the app owner/visitor choose it.
- Generates YouTube chapters, standout highlights, or both.
- Uses overlapping transcript chunks to preserve context near chunk boundaries.
- Removes many duplicate entries and exports timestamp lists.
- Supports three transcript sources: best-effort YouTube caption retrieval, `.srt`/`.vtt` upload, and pasted timestamped text.
- Adds clickable YouTube timestamp links when a video URL is supplied.
- **Visitors do not need an NVIDIA API key.** The app owner configures the key privately in Streamlit Community Cloud Secrets.

## Important: transcript availability

The app's direct caption-fetching option uses `youtube-transcript-api`. YouTube may block requests from cloud-hosting IP addresses. This happens before NVIDIA is called and is separate from NVIDIA authentication.

When direct retrieval is blocked, select **Upload SRT/VTT transcript** or **Paste timestamped transcript**. The transcript must contain timecodes; plain, un-timestamped text cannot provide reliable exact timestamps.

The app analyzes spoken transcript content. It cannot reliably identify visual-only scene changes, silent demonstrations, or events absent from the transcript.

## Configure the private NVIDIA key (required by the app owner)

The app owner must configure a key once. Visitors will not see an API-key input.

### Streamlit Community Cloud

1. Open your app in [Streamlit Community Cloud](https://share.streamlit.io/).
2. Open the app's **Settings** menu, then **Secrets** (the exact menu placement may vary with the dashboard layout).
3. Paste the following TOML, replacing the placeholder with your own NVIDIA API key:

   ```toml
   NVIDIA_API_KEY = "your-real-nvidia-api-key"
   ```

4. Save the secrets and reboot/redeploy the app if prompted.

Do not paste the real key into GitHub, this README, Python source, screenshots, public issue reports, or chat messages. Streamlit makes the secret available to the server-side Python process through `st.secrets`; it is not shown in the visitor interface.

### Local development

1. Create a folder named `.streamlit` in the project directory.
2. Inside it, create a file named `secrets.toml`.
3. Put your real key in that file:

   ```toml
   NVIDIA_API_KEY = "your-real-nvidia-api-key"
   ```

4. Keep `.streamlit/secrets.toml` out of Git. It is already listed in `.gitignore`.

You can alternatively set the `NVIDIA_API_KEY` environment variable.

## Shared-key and usage warning

Because the deployed app uses the owner's NVIDIA key, **all visitors' requests consume the owner's NVIDIA allowance/quota**. Hiding the key protects the credential from the browser, but it does not prevent someone from making many requests to a public app. Check NVIDIA's current endpoint limits and account controls before sharing the app widely. For a public production app, add server-side authentication and robust global rate limiting/usage monitoring before enabling unrestricted access.

## Run locally

1. Install Python 3.10 or newer.
2. Clone or download this repository.
3. Open a terminal in the project folder.
4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Configure `.streamlit/secrets.toml` as described above.
6. Start the app:

   ```bash
   streamlit run timestamp_app.py
   ```

## NVIDIA model configuration

The app uses NVIDIA's OpenAI-compatible endpoint:

- Base URL: `https://integrate.api.nvidia.com/v1`
- Chat endpoint: `/chat/completions`
- Default model: `nvidia/nemotron-3.5-lightning-30b-a3b`

The app owner may optionally override the model privately by adding this line to Streamlit Secrets:

```toml
NVIDIA_MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"
```

Model availability and quotas can change. Check NVIDIA's [model API reference](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b/apireference) before changing the model.

## Deploy on Streamlit Community Cloud

1. Commit `timestamp_app.py`, `requirements.txt`, `README.md`, and `.gitignore` to the root of your GitHub repository.
2. Open [Streamlit Community Cloud](https://share.streamlit.io/) and deploy the repository's `timestamp_app.py`.
3. Open the deployed app's Settings → Secrets and configure `NVIDIA_API_KEY` as described above.
4. Save the secret and reboot the app if necessary.

**Never upload `.streamlit/secrets.toml` with the real key to GitHub.** Only the example file with its placeholder belongs in the repository.

## YouTube chapter notes

For YouTube to interpret a list as chapters, the first timestamp must be `00:00`, there must be at least three timestamps, and each chapter must be at least 10 seconds long. Review the generated output before publishing.

## Troubleshooting

- **App says the NVIDIA connection is not configured:** add `NVIDIA_API_KEY = "..."` in the deployed app's Streamlit Secrets settings, save, and reboot the app.
- **YouTube blocks caption retrieval:** use an SRT/VTT upload or paste a timestamped transcript. This is separate from NVIDIA authentication.
- **NVIDIA authentication/model error:** the app owner should verify the key, model ID, and account quota.
- **No transcript file:** plain text without timestamps is not enough for accurate timestamp generation.

## License

Add a license file before accepting contributions or redistributing the project. Choose a license that matches how you want others to use the code.
