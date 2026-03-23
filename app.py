import uuid
from pathlib import Path

import streamlit as st
import yt_dlp

st.set_page_config(page_title="yt-dlp Downloader", layout="centered")

DOWNLOAD_DIR = Path("downloads")
DOWNLOAD_DIR.mkdir(exist_ok=True)

st.title("yt-dlp Streamlit Downloader")

url = st.text_input("動画 or プレイリスト URL", placeholder="https://...")

col1, col2 = st.columns(2)
with col1:
    format_type = st.selectbox("形式", ["mp4 (video)", "mp3 (audio)"])
with col2:
    resolution = st.selectbox("画質", ["best", "1080p (Full HD)", "720p", "480p"])

col3, col4 = st.columns(2)
with col3:
    include_subtitles = st.checkbox("字幕を保存")
with col4:
    include_thumbnail = st.checkbox("サムネイルを保存")

# セッション状態
if "info" not in st.session_state:
    st.session_state.info = None
if "downloaded_file" not in st.session_state:
    st.session_state.downloaded_file = None
if "download_error" not in st.session_state:
    st.session_state.download_error = None

def human_size(num_bytes: int) -> str:
    if num_bytes is None:
        return "不明"
    units = ["B", "KB", "MB", "GB", "TB"]
    size = float(num_bytes)
    for unit in units:
        if size < 1024 or unit == units[-1]:
            return f"{size:.2f} {unit}"
        size /= 1024

def progress_hook_factory(progress_bar, status_text):
    def hook(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            downloaded = d.get("downloaded_bytes", 0)
            if total:
                percent = min(downloaded / total, 1.0)
                progress_bar.progress(percent)
                status_text.text(f"ダウンロード中: {percent * 100:.1f}%")
        elif d["status"] == "finished":
            progress_bar.progress(1.0)
            status_text.text("ダウンロード完了、後処理中...")
    return hook

def extract_info(target_url: str):
    ydl_opts = {
        "quiet": True,
        "noplaylist": False,
        "skip_download": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        return ydl.extract_info(target_url, download=False)

def get_display_info(info):
    if not info:
        return None, 0

    if isinstance(info, dict) and "entries" in info:
        entries = [e for e in info["entries"] if e]
        if entries:
            return entries[0], len(entries)
    return info, 1

# 先にURLがあるなら情報取得
st.divider()

if url:
    if st.button("動画情報を取得", use_container_width=True):
        try:
            st.session_state.info = extract_info(url)
            st.session_state.download_error = None
        except Exception as e:
            st.session_state.info = None
            st.session_state.download_error = str(e)

info = st.session_state.info

# 取得結果表示を下に出す
st.subheader("取得結果")
if st.session_state.download_error:
    st.error("動画情報の取得に失敗したよ")
    st.code(st.session_state.download_error)

if info:
    display_info, entry_count = get_display_info(info)

    if entry_count > 1:
        st.info(f"プレイリストを検出: {entry_count}件")

    title = display_info.get("title") if isinstance(display_info, dict) else None
    uploader = display_info.get("uploader") if isinstance(display_info, dict) else None
    duration = display_info.get("duration") if isinstance(display_info, dict) else None
    webpage_url = display_info.get("webpage_url") if isinstance(display_info, dict) else url
    thumbnail = display_info.get("thumbnail") if isinstance(display_info, dict) else None

    st.write(f"**タイトル:** {title or '不明'}")
    st.write(f"**投稿者:** {uploader or '不明'}")
    st.write(f"**長さ:** {duration} 秒" if duration else "**長さ:** 不明")
    st.write(f"**URL:** {webpage_url}")

    if thumbnail and include_thumbnail:
        st.image(thumbnail, caption="サムネイル")

    # YouTube系なら埋め込み再生も試す
    if webpage_url and ("youtube.com" in webpage_url or "youtu.be" in webpage_url):
        st.video(webpage_url)

st.divider()

download_clicked = st.button("Download", use_container_width=True)

if download_clicked:
    if not url:
        st.error("URLを入れてね")
        st.stop()

    job_id = uuid.uuid4().hex[:10]
    base_name = f"yt_{job_id}"

    progress_bar = st.progress(0)
    status_text = st.empty()
    hook = progress_hook_factory(progress_bar, status_text)

    if resolution == "1080p (Full HD)":
        video_format = "bestvideo[height<=1080]+bestaudio/best"
    elif resolution == "720p":
        video_format = "bestvideo[height<=720]+bestaudio/best"
    elif resolution == "480p":
        video_format = "bestvideo[height<=480]+bestaudio/best"
    else:
        video_format = "bestvideo+bestaudio/best"

    ydl_opts = {
        "outtmpl": str(DOWNLOAD_DIR / f"{base_name}.%(ext)s"),
        "progress_hooks": [hook],
        "noplaylist": False,
        "quiet": True,
        "windowsfilenames": True,
    }

    if format_type == "mp3 (audio)":
        ydl_opts.update({
            "format": "bestaudio/best",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        })
        expected_suffix = ".mp3"
    else:
        ydl_opts.update({
            "format": video_format,
            "merge_output_format": "mp4",
        })
        expected_suffix = ".mp4"

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        # 生成されたファイルを探す
        target_path = DOWNLOAD_DIR / f"{base_name}{expected_suffix}"
        if not target_path.exists():
            candidates = sorted(
                DOWNLOAD_DIR.glob(f"{base_name}.*"),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            target_path = candidates[0] if candidates else None

        if not target_path or not target_path.exists():
            st.error("ダウンロードは終わったけど、ファイルが見つからなかった")
        else:
            st.session_state.downloaded_file = str(target_path)
            st.success("ダウンロード完了")

    except Exception as e:
        st.error("ダウンロード失敗")
        st.code(str(e))

# ダウンロード後の表示
if st.session_state.downloaded_file:
    file_path = Path(st.session_state.downloaded_file)
    if file_path.exists():
        st.subheader("ダウンロードしたファイル")
        st.write(f"**ファイル名:** {file_path.name}")
        st.write(f"**サイズ:** {human_size(file_path.stat().st_size)}")

        if file_path.suffix.lower() == ".mp4":
            st.video(str(file_path))
            mime_type = "video/mp4"
        elif file_path.suffix.lower() == ".mp3":
            st.audio(str(file_path))
            mime_type = "audio/mpeg"
        else:
            mime_type = "application/octet-stream"

        with open(file_path, "rb") as f:
            st.download_button(
                "このファイルを保存",
                data=f,
                file_name=file_path.name,
                mime=mime_type,
                use_container_width=True,
            )
