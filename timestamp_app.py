"""Universal YouTube Timestamp Studio — NVIDIA NIM edition.

Install: pip install -r requirements.txt
Run:     streamlit run timestamp_app.py

Direct YouTube caption retrieval is best-effort. Cloud-hosted app IPs can be
blocked by YouTube; upload a timestamped SRT/VTT file or paste timestamped
transcript text as a fallback.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import streamlit as st
from youtube_transcript_api import YouTubeTranscriptApi

st.set_page_config(page_title="YouTube Timestamp Studio", page_icon="⏱️", layout="wide")

DEFAULT_MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"


def load_nvidia_api_key() -> str:
    """Read the app owner's key from Streamlit secrets or an environment variable.

    The key is never requested from or displayed to visitors.
    """
    env_key = os.environ.get("NVIDIA_API_KEY", "").strip()
    if env_key:
        return env_key
    try:
        return str(st.secrets.get("NVIDIA_API_KEY", "")).strip()
    except Exception:
        # Streamlit raises when no secrets file/settings are configured.
        return ""


def load_model_id() -> str:
    """Allow the app owner to override the model privately in Streamlit secrets."""
    try:
        return str(st.secrets.get("NVIDIA_MODEL", DEFAULT_MODEL)).strip() or DEFAULT_MODEL
    except Exception:
        return DEFAULT_MODEL
LANGUAGES = {
    "Auto": "Auto", "English": "en", "Hindi": "hi", "Bengali": "bn",
    "Spanish": "es", "French": "fr", "German": "de", "Japanese": "ja",
    "Korean": "ko", "Portuguese": "pt", "Arabic": "ar",
}
VIDEO_TYPES = [
    "Auto-detect", "Tutorial / How-to", "Podcast", "Interview", "Gaming",
    "Vlog", "Commentary", "Documentary", "Review / Comparison", "News",
    "Sports", "Cooking", "Lecture / Educational", "Music / Performance",
    "Storytelling", "Livestream", "Other",
]


def extract_video_id(value: str) -> str | None:
    value = (value or "").strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", value):
        return value
    try:
        parsed = urlparse(value)
        host = (parsed.netloc or "").lower()
        if host.endswith("youtu.be"):
            candidate = parsed.path.strip("/").split("/")[0]
        elif "youtube.com" in host:
            if parsed.path == "/watch":
                candidate = parse_qs(parsed.query).get("v", [""])[0]
            else:
                parts = [p for p in parsed.path.split("/") if p]
                candidate = parts[1] if len(parts) >= 2 and parts[0] in {"shorts", "live", "embed"} else ""
        else:
            return None
        return candidate if re.fullmatch(r"[A-Za-z0-9_-]{11}", candidate or "") else None
    except Exception:
        return None


def format_time(seconds: float) -> str:
    total = max(0, int(seconds))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours}:{minutes:02}:{secs:02}" if hours else f"{minutes}:{secs:02}"


def timestamp_to_seconds(value: str) -> float:
    value = value.strip().replace(",", ".")
    parts = value.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    raise ValueError(f"Unsupported timestamp: {value}")


@st.cache_data(show_spinner=False, ttl=1800)
def get_youtube_transcript(video_id: str, preferred_language: str = "Auto"):
    """Best-effort transcript fetch. Cloud provider IPs may be blocked by YouTube."""
    api = YouTubeTranscriptApi()
    tracks = list(api.list(video_id))
    if not tracks:
        raise ValueError("This video does not expose a transcript track.")

    chosen = None
    if preferred_language != "Auto":
        chosen = next((t for t in tracks if t.language_code.lower().startswith(preferred_language.lower())), None)
    if chosen is None:
        chosen = next((t for t in tracks if t.language_code.lower().startswith("en")), None)
    if chosen is None:
        chosen = next((t for t in tracks if t.language_code.lower().startswith("hi")), tracks[0])

    rows = []
    for item in chosen.fetch():
        text = re.sub(r"\s+", " ", str(item.text)).strip()
        if text:
            rows.append({"start": float(item.start), "end": float(item.start) + float(getattr(item, "duration", 1.0)), "text": text})
    if not rows:
        raise ValueError("The selected transcript is empty.")
    return rows, chosen.language, chosen.language_code


def parse_srt_vtt(content: str) -> list[dict[str, Any]]:
    """Parse common SRT/VTT cue blocks while preserving their start times."""
    content = content.replace("\ufeff", "").replace("\r\n", "\n").replace("\r", "\n")
    lines = content.split("\n")
    timing = re.compile(
        r"^\s*(\d{1,2}:\d{2}(?::\d{2})?[,.]\d{1,3})\s+-->\s+"
        r"(\d{1,2}:\d{2}(?::\d{2})?[,.]\d{1,3})"
    )
    rows = []
    i = 0
    while i < len(lines):
        match = timing.match(lines[i])
        if not match:
            i += 1
            continue
        start = timestamp_to_seconds(match.group(1))
        end = timestamp_to_seconds(match.group(2))
        i += 1
        caption_lines = []
        while i < len(lines) and lines[i].strip():
            line = lines[i].strip()
            if not line.startswith(("NOTE", "STYLE", "REGION")):
                caption_lines.append(line)
            i += 1
        caption = re.sub(r"<[^>]+>", "", " ".join(caption_lines))
        caption = re.sub(r"&amp;", "&", caption)
        caption = re.sub(r"\s+", " ", caption).strip()
        if caption and end > start:
            rows.append({"start": start, "end": end, "text": caption})
        i += 1
    if not rows:
        raise ValueError("No timestamped captions found. Upload an SRT/VTT file with cue timestamps.")
    return rows


def parse_timed_text(content: str) -> list[dict[str, Any]]:
    """Parse lines such as [00:01:23] words or 01:23 - words."""
    rows = []
    pattern = re.compile(r"^\s*\[?(\d{1,2}:\d{2}(?::\d{2})?)\]?\s*(?:\||-|–|:)?\s+(.+?)\s*$")
    for line in content.replace("\ufeff", "").splitlines():
        match = pattern.match(line)
        if match:
            try:
                start = timestamp_to_seconds(match.group(1))
            except ValueError:
                continue
            text = re.sub(r"\s+", " ", match.group(2)).strip()
            if text:
                rows.append({"start": start, "end": start + 3.0, "text": text})
    if not rows:
        raise ValueError("No time-coded lines found. Use lines like [00:01:23] Spoken words, or upload SRT/VTT.")
    return rows


def chunk_entries(entries: list[dict[str, Any]], max_chars: int = 10500, overlap_seconds: int = 40) -> list[str]:
    chunks: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    count = 0
    for entry in entries:
        line = f"[{entry['start']:.1f}] {entry['text']}"
        if current and count + len(line) > max_chars:
            chunks.append(current)
            boundary = current[-1]["start"]
            current = [e for e in current if e["start"] >= boundary - overlap_seconds]
            count = sum(len(e["text"]) + 24 for e in current)
        current.append(entry)
        count += len(line)
    if current:
        chunks.append(current)
    return ["\n".join(f"[{e['start']:.1f}] {e['text']}" for e in c) for c in chunks]


def parse_model_json(text: str) -> dict[str, Any]:
    text = re.sub(r"```(?:json)?", "", text, flags=re.IGNORECASE).strip()
    decoder = json.JSONDecoder()
    for position, char in enumerate(text):
        if char == "{":
            try:
                value, _ = decoder.raw_decode(text[position:])
                if isinstance(value, dict):
                    return value
            except json.JSONDecodeError:
                continue
    raise ValueError("The AI response was not valid JSON. Try again or choose another model.")


def analyze_chunk(api_key: str, model: str, chunk: str, video_type: str,
                  output_type: str, title_hint: str, chunk_number: int, total_chunks: int):
    from openai import OpenAI

    client = OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=api_key,
        timeout=120.0,
        max_retries=2,
    )
    type_rule = (
        "Infer the format from the transcript; do not assume it is a lecture."
        if video_type == "Auto-detect" else f"Treat the format as {video_type}."
    )
    requested = {
        "Chapters": "Return meaningful chapters only; highlights must be an empty array.",
        "Highlights": "Return standalone highlights only; chapters must be an empty array.",
        "Both": "Return both meaningful chapters and standout highlights.",
    }[output_type]

    prompt = f"""You are an expert YouTube editor and transcript analyst.
Create accurate timestamps from the transcript. The numbers in square brackets are
absolute seconds from the beginning of the original video.

Video title/context: {title_hint or 'Not supplied'}
Format: {type_rule}
Requested result: {requested}
This is chunk {chunk_number} of {total_chunks}.

Identify real changes in subject, subtopic, activity, story beat, task, match/round,
question, or speaker focus. Adapt to the content's natural structure:
- Tutorials: setup, distinct steps/features, demos, troubleshooting, result.
- Lectures: concepts, definitions, examples, derivations, applications.
- Podcasts/interviews: meaningful topic or question changes, not every speaker turn.
- Gaming/sports: rounds, objectives, major events, match transitions, analysis.
- Reviews: items, criteria, tests, pros/cons, verdict.
- Vlogs/documentaries/stories: distinct events, places, narrative phases when stated.
- Cooking: preparation stages, techniques, cooking stages, result.
- News/commentary: separate stories, claims, evidence, conclusions.
- Music/performance: only use sections that the spoken transcript identifies.
- Any other format: infer its natural sections; do not force the examples above.

Rules:
1. Use only evidence present in this transcript; never invent visuals or events.
2. Place each start at the first transcript line belonging to that section.
3. Titles must be concise, specific, and descriptive.
4. Avoid duplicate titles and avoid splitting one continuous topic needlessly.
5. Do not force a chapter count or equal chapter lengths.
6. Chapters should usually be 45+ seconds apart, except for clear short segments.
7. Highlights must be genuinely useful, notable, surprising, funny, or important based
   on the transcript. Do not call something viral without evidence.
8. Return only entries whose start is within this chunk. Overlap duplicates are removed later.
9. Keep timestamps chronological. Use numbers (seconds), not clock strings.
10. If uncertain, return fewer entries rather than guessing.

Return ONLY valid JSON, no markdown:
{{
  "detected_type": "brief category",
  "chapters": [{{"start": 0, "title": "Specific title", "reason": "brief evidence"}}],
  "highlights": [{{"start": 0, "end": 30, "title": "Specific moment", "reason": "brief evidence"}}]
}}

Transcript:
{chunk}
"""
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
        max_tokens=5000,
    )
    content = response.choices[0].message.content or ""
    return parse_model_json(content)


def normalize_results(payloads: list[dict[str, Any]], duration: float, output_type: str):
    chapters: list[dict[str, Any]] = []
    highlights: list[dict[str, Any]] = []
    detected_types = []
    for payload in payloads:
        if payload.get("detected_type"):
            detected_types.append(str(payload["detected_type"]).strip())
        for item in payload.get("chapters", []):
            try:
                start = float(item["start"])
                title = str(item["title"]).strip()
                if 0 <= start < duration and title:
                    chapters.append({"start": start, "title": title, "reason": str(item.get("reason", "")).strip()})
            except (KeyError, TypeError, ValueError):
                continue
        for item in payload.get("highlights", []):
            try:
                start, end = float(item["start"]), float(item["end"])
                title = str(item["title"]).strip()
                if 0 <= start < end <= duration and title:
                    highlights.append({"start": start, "end": end, "title": title, "reason": str(item.get("reason", "")).strip()})
            except (KeyError, TypeError, ValueError):
                continue

    chapters.sort(key=lambda x: x["start"])
    clean_chapters = []
    for item in chapters:
        duplicate = next((old for old in clean_chapters
                          if abs(old["start"] - item["start"]) <= 35
                          or old["title"].casefold() == item["title"].casefold()), None)
        if duplicate is None:
            clean_chapters.append(item)
        elif len(item["title"]) > len(duplicate["title"]):
            duplicate.update(item)

    highlights.sort(key=lambda x: x["start"])
    clean_highlights = []
    for item in highlights:
        duplicate = next((old for old in clean_highlights
                          if abs(old["start"] - item["start"]) <= 20
                          and old["title"].casefold() == item["title"].casefold()), None)
        if duplicate is None:
            clean_highlights.append(item)

    if output_type in ("Chapters", "Both") and clean_chapters:
        if clean_chapters[0]["start"] > 0:
            clean_chapters.insert(0, {"start": 0.0, "title": "Start", "reason": "YouTube chapter lists start at 00:00."})
        valid = []
        for item in clean_chapters:
            if not valid or item["start"] - valid[-1]["start"] >= 10:
                valid.append(item)
        clean_chapters = valid

    detected = max(set(detected_types), key=detected_types.count) if detected_types else "Unknown"
    return clean_chapters, clean_highlights, detected


# -------------------------------- UI --------------------------------------
st.title("⏱️ YouTube Timestamp Studio")
st.caption("Meaning-aware chapters and highlights for tutorials, podcasts, gaming, vlogs, reviews, lectures and more.")

model = load_model_id()

with st.sidebar:
    st.header("Analysis settings")
    st.caption("AI analysis is powered by NVIDIA. The app owner manages the API connection securely; visitors do not need an API key.")
    st.selectbox("Video type", VIDEO_TYPES, key="video_type")
    st.radio("Generate", ["Chapters", "Highlights", "Both"], key="output_type")
    st.selectbox("Transcript language", list(LANGUAGES.keys()), key="preferred_language")
    st.text_input("Video title (optional)", placeholder="Helps the AI understand context", key="title_hint")
    st.caption(f"AI model: {model}")
    st.caption("Transcript retrieval is separate from AI analysis and may be blocked on cloud-hosted servers.")

video_url = st.text_input("YouTube video URL (optional when using a transcript file)", placeholder="https://www.youtube.com/watch?v=...")
transcript_source = st.radio(
    "Transcript source",
    ["Try fetching YouTube captions", "Upload SRT/VTT transcript", "Paste timestamped transcript"],
    horizontal=True,
)

uploaded_file = None
pasted_transcript = ""
if transcript_source == "Upload SRT/VTT transcript":
    uploaded_file = st.file_uploader("Upload a timestamped subtitle file", type=["srt", "vtt"])
elif transcript_source == "Paste timestamped transcript":
    pasted_transcript = st.text_area(
        "Paste transcript lines with timestamps",
        height=180,
        placeholder="[00:00] Welcome to the video\n[00:18] Today we will cover...",
    )

if st.button("✨ Generate timestamps", type="primary", use_container_width=True):
    api_key = load_nvidia_api_key()
    video_type = st.session_state.get("video_type", "Auto-detect")
    output_type = st.session_state.get("output_type", "Chapters")
    preferred_language = st.session_state.get("preferred_language", "Auto")
    title_hint = st.session_state.get("title_hint", "")

    if not api_key:
        st.error("The app owner has not configured the NVIDIA API connection yet. Please try again later.")
        st.stop()

    vid = extract_video_id(video_url)
    if video_url.strip() and not vid:
        st.error("That YouTube URL does not look valid. Check the link or leave it blank when using a transcript file.")
        st.stop()
    try:
        with st.spinner("Loading timestamped transcript..."):
            if transcript_source == "Try fetching YouTube captions":
                if not vid:
                    st.error("Enter a YouTube URL to fetch captions.")
                    st.stop()
                entries, language_name, lang_code = get_youtube_transcript(vid, LANGUAGES[preferred_language])
                source_label = f"YouTube captions · {language_name} ({lang_code})"
            elif transcript_source == "Upload SRT/VTT transcript":
                if uploaded_file is None:
                    st.error("Upload an SRT or VTT file first.")
                    st.stop()
                raw = uploaded_file.getvalue().decode("utf-8-sig", errors="replace")
                entries = parse_srt_vtt(raw)
                source_label = f"Uploaded {uploaded_file.name}"
            else:
                if not pasted_transcript.strip():
                    st.error("Paste a timestamped transcript first.")
                    st.stop()
                entries = parse_timed_text(pasted_transcript)
                source_label = "Pasted timestamped transcript"

        duration = max(float(e.get("end", e["start"] + 1)) for e in entries)
        duration = max(duration, max(e["start"] for e in entries) + 1)
        chunks = chunk_entries(entries)
        st.info(f"Source: {source_label} · {len(entries):,} caption lines · {len(chunks)} analysis part(s)")

        payloads = []
        progress = st.progress(0, text="Analyzing content structure with NVIDIA...")
        for index, chunk in enumerate(chunks, start=1):
            payloads.append(analyze_chunk(
                api_key, model, chunk, video_type, output_type,
                title_hint.strip(), index, len(chunks),
            ))
            progress.progress(index / len(chunks), text=f"Analyzed part {index} of {len(chunks)}")
        progress.empty()

        chapters, highlights, detected = normalize_results(payloads, duration, output_type)
        st.session_state["timestamp_result"] = {
            "video_id": vid, "chapters": chapters, "highlights": highlights,
            "detected": detected, "source": source_label, "output_type": output_type,
        }
    except Exception as exc:
        error_text = str(exc)
        if "block" in error_text.lower() or "ip" in error_text.lower() or "transcript" in error_text.lower():
            st.error(f"Transcript step failed: {error_text}")
            st.info("This may be YouTube blocking the cloud server IP. Switch Transcript source to 'Upload SRT/VTT transcript' or 'Paste timestamped transcript'. The NVIDIA model is not reached until a transcript has loaded.")
        else:
            st.error(f"Could not generate timestamps: {error_text}")
            st.caption("The app owner should check the private NVIDIA API key, model availability, and account quota in the hosting settings and NVIDIA account.")

if "timestamp_result" in st.session_state:
    result = st.session_state["timestamp_result"]
    vid = result["video_id"]
    chapters = result["chapters"]
    highlights = result["highlights"]
    st.divider()
    st.subheader("Analysis")
    c1, c2, c3 = st.columns(3)
    c1.metric("Detected format", result["detected"])
    c2.metric("Chapters", len(chapters))
    c3.metric("Highlights", len(highlights))
    st.caption(f"Transcript source: {result['source']}")

    if chapters:
        st.subheader("YouTube chapters")
        chapter_text = "\n".join(f"{format_time(x['start'])} {x['title']}" for x in chapters)
        st.code(chapter_text, language=None)
        st.download_button("Download chapters (.txt)", chapter_text, file_name="youtube_chapters.txt", mime="text/plain")
        for item in chapters:
            if vid:
                link = f"https://www.youtube.com/watch?v={vid}&t={int(item['start'])}s"
                st.markdown(f"- [{format_time(item['start'])}]({link}) **{item['title']}**")
            else:
                st.markdown(f"- **{format_time(item['start'])}** {item['title']}")
            if item["reason"]:
                st.caption(item["reason"])

    if highlights:
        st.subheader("Standout moments")
        highlight_text = "\n".join(f"{format_time(x['start'])}–{format_time(x['end'])}  {x['title']}" for x in highlights)
        st.code(highlight_text, language=None)
        st.download_button("Download highlights (.txt)", highlight_text, file_name="youtube_highlights.txt", mime="text/plain")
        for item in highlights:
            if vid:
                st.markdown(f"- [{format_time(item['start'])}–{format_time(item['end'])}](https://www.youtube.com/watch?v={vid}&t={int(item['start'])}s) **{item['title']}**")
            else:
                st.markdown(f"- **{format_time(item['start'])}–{format_time(item['end'])}** {item['title']}")
            if item["reason"]:
                st.caption(item["reason"])

    if not chapters and not highlights:
        st.warning("No reliable sections were found. The transcript may be too short or may not contain clear topic changes.")
    st.caption("Review timestamps before publishing. Transcript analysis cannot identify visual-only changes that are absent from the transcript.")
