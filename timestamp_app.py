"""
Universal YouTube Timestamp Studio
----------------------------------
Install:
    pip install streamlit "youtube-transcript-api>=1.0.0" anthropic

Run:
    streamlit run timestamp_app.py

The app analyzes transcript meaning (not just fixed time blocks) to identify
topic changes, sections, demonstrations, questions, story beats and highlights.
It requires an available YouTube transcript/captions track.
"""

from __future__ import annotations

import json
import re
from typing import Any

import streamlit as st
from youtube_transcript_api import YouTubeTranscriptApi


# ----------------------------- Configuration -----------------------------

st.set_page_config(
    page_title="YouTube Timestamp Studio",
    page_icon="⏱️",
    layout="wide",
)

DEFAULT_MODEL = "claude-haiku-5-5"
VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


# ----------------------------- Core helpers ------------------------------

def extract_video_id(url: str) -> str | None:
    """Accept standard, shortened, Shorts, live and embed YouTube URLs."""
    url = url.strip()
    if VIDEO_ID_RE.fullmatch(url):
        return url

    patterns = (
        r"(?:youtube\.com/watch\?.*?v=)([A-Za-z0-9_-]{11})",
        r"(?:youtu\.be/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/(?:shorts|live|embed)/)([A-Za-z0-9_-]{11})",
    )
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def format_time(seconds: float, always_hours: bool = False) -> str:
    total = max(0, int(seconds))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours or always_hours:
        return f"{hours}:{minutes:02}:{secs:02}"
    return f"{minutes}:{secs:02}"


@st.cache_data(show_spinner=False, ttl=3600)
def get_transcript(video_id: str, preferred_language: str = "Auto"):
    """Fetch a human or auto-generated transcript, preferring the chosen language."""
    api = YouTubeTranscriptApi()
    tracks = list(api.list(video_id))
    if not tracks:
        raise ValueError("No transcript tracks are available for this video.")

    if preferred_language != "Auto":
        exact = [t for t in tracks if t.language_code.lower().startswith(preferred_language.lower())]
        chosen = exact[0] if exact else None
    else:
        chosen = None

    if chosen is None:
        # Prefer English, then Hindi, then the first available track.
        chosen = next(
            (t for t in tracks if t.language_code.lower() in ("en", "en-us", "en-in")),
            None,
        ) or next(
            (t for t in tracks if t.language_code.lower().startswith("hi")),
            tracks[0],
        )

    fetched = chosen.fetch()
    entries = []
    for item in fetched:
        start = float(item.start)
        text = re.sub(r"\s+", " ", str(item.text)).strip()
        if text:
            entries.append({"start": start, "text": text})

    if not entries:
        raise ValueError("The selected transcript is empty.")
    return entries, chosen.language, chosen.language_code


def make_chunks(entries: list[dict[str, Any]], target_chars: int = 10500,
                overlap_seconds: int = 45):
    """
    Build overlapping transcript chunks by text size, not arbitrary fixed
    30-second blocks. Overlap preserves context around chunk boundaries.
    """
    chunks = []
    current = []
    chars = 0

    for entry in entries:
        line = f"[{entry['start']:.1f}] {entry['text']}"
        if current and chars + len(line) > target_chars:
            chunks.append(current)
            boundary = current[-1]["start"]
            current = [
                e for e in current
                if e["start"] >= boundary - overlap_seconds
            ]
            chars = sum(len(e["text"]) + 24 for e in current)

        current.append(entry)
        chars += len(line)

    if current:
        chunks.append(current)

    return [
        "\n".join(f"[{e['start']:.1f}] {e['text']}" for e in chunk)
        for chunk in chunks
    ]


def extract_json(text: str):
    """Parse JSON even if the model wraps it in a markdown code fence."""
    cleaned = re.sub(r"```(?:json)?", "", text, flags=re.IGNORECASE).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start < 0 or end < start:
        raise ValueError("The AI returned an unreadable response. Try again.")
    return json.loads(cleaned[start:end + 1])


def analyze_chunk(api_key: str, model: str, video_type: str, output_type: str,
                  chunk: str, chunk_number: int, total_chunks: int,
                  title_hint: str):
    import anthropic

    client = anthropic.Anthropic(api_key=api_key)

    type_instruction = (
        "Infer the content category from the transcript. Do not assume it is a lecture. "
        "It may be a tutorial, podcast, interview, gaming video, vlog, commentary, "
        "documentary, review, news report, sports analysis, cooking video, music/performance, "
        "storytelling, livestream, or another format. Be specific when evidence supports it."
        if video_type == "Auto-detect"
        else f"Treat the video as this format: {video_type}."
    )

    output_instruction = {
        "Chapters": "Return meaningful chapters only.",
        "Highlights": "Return standout moments only, not a full chapter list.",
        "Both": "Return both meaningful chapters and standout moments.",
    }[output_type]

    prompt = f"""
You are an expert YouTube editor and transcript analyst.

GOAL
Create accurate, useful timestamps for a YouTube video. Distinguish genuine
changes in subject, subtopic, activity, speaker focus, story beat, or segment.
Do not create a new chapter merely because time has passed.

VIDEO CONTEXT
Video title/context supplied by user: {title_hint or "Not supplied"}
Video format: {type_instruction}
Requested output: {output_instruction}
This is transcript chunk {chunk_number} of {total_chunks}. Timestamps are absolute
seconds from the start of the original video.

HOW TO DISTINGUISH CONTENT
- Follow the actual meaning and progression of the transcript.
- For tutorials/how-to videos: separate setup, each distinct procedure or feature,
  demonstrations, troubleshooting, results and wrap-up when present.
- For lectures/educational videos: separate concepts, definitions, examples,
  derivations, applications and recap when there is a real transition.
- For podcasts/interviews: use meaningful question/topic changes, not every speaker turn.
- For gaming/sports: distinguish matches/rounds, objectives, major events, analysis
  and transitions when the transcript makes them clear.
- For reviews/comparisons: distinguish products, criteria, tests, pros/cons and verdict.
- For vlogs/documentaries/stories: use distinct locations, events, narrative phases
  or subjects only when supported by the words.
- For music/performance: only create sections if spoken transcript context identifies
  them; do not invent song sections from absent audio evidence.
- For news/commentary: distinguish separate stories, claims, evidence and conclusions.
- For cooking: distinguish preparation stages, ingredients/processes and final result.
- For any other format: identify its natural structure rather than forcing the examples above.

STRICT ACCURACY RULES
1. Every start time must point to the beginning of the relevant content in the transcript.
2. Never invent a topic, event, speaker, visual scene, or timestamp.
3. Titles must be short, specific, descriptive and understandable without context.
4. Avoid vague titles such as "Introduction", "More Details", "Interesting Part",
   "Discussion", or "Conclusion" unless the transcript makes that exact label useful.
5. Do not split one continuous topic into several chapters just to increase the count.
6. Do not merge clearly different topics into one chapter.
7. Do not create duplicate or near-duplicate entries.
8. Use the transcript's language for titles unless the user requested otherwise.
9. If evidence is insufficient, return fewer entries rather than guessing.
10. Only include entries whose start timestamp falls inside this chunk. A boundary
    topic may be returned again in overlapping chunks; it will be deduplicated later.

CHAPTER GUIDANCE
- Aim for a chapter at each meaningful content transition.
- A chapter should usually be at least 45 seconds long, but shorter segments are
  acceptable when a real, important transition occurs.
- Do not force a minimum chapter count or equal chapter lengths.
- Chapter starts should be chronological.

HIGHLIGHT GUIDANCE
- Highlights are concise, worthwhile moments: a key insight, strong explanation,
  surprising reveal, useful tip, funny exchange, major turning point or memorable event.
- Do not label a moment "viral" or claim it is funny/surprising unless the transcript
  supports that judgement.
- Keep each highlight's start and end within the available transcript range.
- Avoid highlights that are just generic greetings or filler.

OUTPUT
Return ONLY valid JSON in this exact structure:
{{
  "detected_type": "short content category",
  "chapters": [
    {{"start": 0, "title": "Specific chapter title", "reason": "brief evidence-based reason"}}
  ],
  "highlights": [
    {{"start": 0, "end": 45, "title": "Specific moment", "reason": "brief evidence-based reason"}}
  ]
}}

For output types Chapters or Highlights, leave the unrequested array empty.
Use numeric seconds, not clock strings.

TRANSCRIPT
{chunk}
"""

    response = client.messages.create(
        model=model,
        max_tokens=5000,
        temperature=0,
        messages=[{"role": "user", "content": prompt}],
    )
    text = "".join(
        block.text for block in response.content if getattr(block, "type", None) == "text"
    )
    return extract_json(text)


def normalize_results(payloads, duration: float, output_type: str):
    chapters, highlights, detected_types = [], [], []

    for payload in payloads:
        if payload.get("detected_type"):
            detected_types.append(str(payload["detected_type"]).strip())

        for item in payload.get("chapters", []):
            try:
                start = float(item["start"])
                title = str(item["title"]).strip()
                if 0 <= start < duration and title:
                    chapters.append({
                        "start": start,
                        "title": title,
                        "reason": str(item.get("reason", "")).strip(),
                    })
            except (KeyError, TypeError, ValueError):
                continue

        for item in payload.get("highlights", []):
            try:
                start, end = float(item["start"]), float(item["end"])
                title = str(item["title"]).strip()
                if 0 <= start < end <= duration and title:
                    highlights.append({
                        "start": start,
                        "end": end,
                        "title": title,
                        "reason": str(item.get("reason", "")).strip(),
                    })
            except (KeyError, TypeError, ValueError):
                continue

    # Deduplicate overlap repeats while preserving genuinely different nearby topics.
    chapters.sort(key=lambda x: x["start"])
    clean_chapters = []
    for item in chapters:
        duplicate = next(
            (old for old in clean_chapters
             if abs(old["start"] - item["start"]) <= 35
             or old["title"].casefold() == item["title"].casefold()),
            None,
        )
        if duplicate is None:
            clean_chapters.append(item)
        elif len(item["title"]) > len(duplicate["title"]):
            duplicate.update(item)

    highlights.sort(key=lambda x: x["start"])
    clean_highlights = []
    for item in highlights:
        duplicate = next(
            (old for old in clean_highlights
             if abs(old["start"] - item["start"]) <= 20
             and old["title"].casefold() == item["title"].casefold()),
            None,
        )
        if duplicate is None:
            clean_highlights.append(item)

    # YouTube chapter rules: first chapter at 00:00 and at least 3 chapters,
    # each at least 10 seconds long. Do not silently fabricate a missing intro.
    if output_type in ("Chapters", "Both") and clean_chapters:
        if clean_chapters[0]["start"] > 0:
            clean_chapters.insert(0, {
                "start": 0.0,
                "title": "Start",
                "reason": "YouTube chapter lists must begin at 00:00.",
            })
        valid = []
        for item in clean_chapters:
            if not valid or item["start"] - valid[-1]["start"] >= 10:
                valid.append(item)
        clean_chapters = valid

    detected = max(set(detected_types), key=detected_types.count) if detected_types else "Unknown"
    return clean_chapters, clean_highlights, detected


# --------------------------------- UI -------------------------------------

st.title("⏱️ YouTube Timestamp Studio")
st.caption("Meaning-aware chapters and highlights for tutorials, podcasts, gaming, vlogs, reviews, lectures and more.")

with st.sidebar:
    st.header("Analysis settings")
    api_key = st.text_input("Anthropic API key", type="password",
                            help="Used for analysis. Keep it private.")
    model = st.text_input("Claude model", value=DEFAULT_MODEL,
                          help="Change this if your Anthropic account uses a different model ID.")
    video_type = st.selectbox(
        "Video type",
        ["Auto-detect", "Tutorial / How-to", "Podcast", "Interview", "Gaming",
         "Vlog", "Commentary", "Documentary", "Review / Comparison", "News",
         "Sports", "Cooking", "Lecture / Educational", "Music / Performance",
         "Storytelling", "Livestream", "Other"],
    )
    output_type = st.radio("Generate", ["Chapters", "Highlights", "Both"])
    preferred_language = st.selectbox(
        "Transcript language",
        ["Auto", "English", "Hindi", "Bengali", "Spanish", "French", "German",
         "Japanese", "Korean", "Portuguese", "Arabic"],
    )
    title_hint = st.text_input("Video title (optional)",
                               placeholder="Helps the AI understand the context")
    st.caption("The app analyzes captions. It cannot reliably detect visual-only scene changes or events absent from the transcript.")

video_url = st.text_input("YouTube video URL", placeholder="https://www.youtube.com/watch?v=...")
analyze = st.button("✨ Generate timestamps", type="primary", use_container_width=True)

if analyze:
    vid = extract_video_id(video_url)
    if not vid:
        st.error("Enter a valid YouTube video URL.")
        st.stop()
    if not api_key.strip():
        st.error("Add your Anthropic API key in the sidebar.")
        st.stop()

    language_code = {
        "English": "en", "Hindi": "hi", "Bengali": "bn", "Spanish": "es",
        "French": "fr", "German": "de", "Japanese": "ja", "Korean": "ko",
        "Portuguese": "pt", "Arabic": "ar",
    }.get(preferred_language, "Auto")

    try:
        with st.spinner("Fetching captions..."):
            entries, language_name, language_code_used = get_transcript(vid, language_code)
        duration = max(e["start"] for e in entries) + 1
        chunks = make_chunks(entries)

        st.info(f"Transcript: {language_name} ({language_code_used}) · {len(entries):,} caption lines · {len(chunks)} analysis part(s)")

        payloads = []
        progress = st.progress(0, text="Understanding the video structure...")
        for index, chunk in enumerate(chunks, start=1):
            payloads.append(
                analyze_chunk(
                    api_key.strip(), model.strip(), video_type, output_type,
                    chunk, index, len(chunks), title_hint.strip(),
                )
            )
            progress.progress(index / len(chunks),
                              text=f"Analyzed part {index} of {len(chunks)}")
        progress.empty()

        chapters, highlights, detected = normalize_results(payloads, duration, output_type)
        st.session_state["timestamp_result"] = {
            "video_id": vid,
            "chapters": chapters,
            "highlights": highlights,
            "detected": detected,
            "language": language_name,
            "output_type": output_type,
        }
    except Exception as exc:
        st.error(f"Could not generate timestamps: {exc}")
        st.caption("Common causes: captions are disabled, the video is restricted, the selected language is unavailable, or the API key/model is invalid.")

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

    if chapters:
        st.subheader("YouTube chapters")
        chapter_text = "\n".join(
            f"{format_time(item['start'])} {item['title']}" for item in chapters
        )
        st.code(chapter_text, language=None)
        st.download_button("Download chapters (.txt)", chapter_text,
                           file_name=f"{vid}_chapters.txt", mime="text/plain")
        for item in chapters:
            link = f"https://www.youtube.com/watch?v={vid}&t={int(item['start'])}s"
            st.markdown(f"- [{format_time(item['start'])}]({link}) **{item['title']}**")
            if item["reason"]:
                st.caption(item["reason"])

    if highlights:
        st.subheader("Standout moments")
        highlight_text = "\n".join(
            f"{format_time(item['start'])}–{format_time(item['end'])}  {item['title']}"
            for item in highlights
        )
        st.code(highlight_text, language=None)
        st.download_button("Download highlights (.txt)", highlight_text,
                           file_name=f"{vid}_highlights.txt", mime="text/plain")
        for item in highlights:
            link = f"https://www.youtube.com/watch?v={vid}&t={int(item['start'])}s"
            st.markdown(
                f"- [{format_time(item['start'])}–{format_time(item['end'])}]({link}) "
                f"**{item['title']}**"
            )
            if item["reason"]:
                st.caption(item["reason"])

    if not chapters and not highlights:
        st.warning("No reliable sections were found. The transcript may be too short or lack clear topic changes.")

    st.caption("Review timestamps before publishing. Transcript-based analysis can miss visual-only transitions.")
