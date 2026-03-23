import streamlit as st
import yt_dlp
from pathlib import Path

st.set_page_config(page_title="Downloader")

st.title("Video Downloader")

url = st.text_input("URL")

format_type = st.selectbox(
    "形式",
    ["mp4 (video)", "mp3 (audio)"]
)

resolution = st.selectbox(
    "画質",
    ["Full HD 1080p","720p","480p","best"]
)

save_dir = "downloads"

Path(save_dir).mkdir(exist_ok=True)

progress = st.progress(0)
status = st.empty()

def hook(d):
    if d["status"] == "downloading":
        if d.get("total_bytes"):
            percent = d["downloaded_bytes"]/d["total_bytes"]
            progress.progress(percent)
            status.write(f"{round(percent*100,1)}%")

video_preview = None

if url:
    st.divider()
    st.subheader("取得できた動画")

    try:
        with yt_dlp.YoutubeDL({}) as ydl:
            info = ydl.extract_info(url, download=False)

            title = info.get("title")
            thumb = info.get("thumbnail")

            st.write(title)

            if thumb:
                st.image(thumb)

            if "youtube.com" in url or "youtu.be" in url:
                st.video(url)

            video_preview = info

    except Exception as e:
        st.error("動画情報取得失敗")
        st.error(e)

st.divider()

if st.button("Download"):

    if not url:
        st.error("URL入れて")
        st.stop()

    if resolution == "Full HD 1080p":
        fmt = "bestvideo[height<=1080]+bestaudio/best"
    elif resolution == "720p":
        fmt = "bestvideo[height<=720]+bestaudio/best"
    elif resolution == "480p":
        fmt = "bestvideo[height<=480]+bestaudio/best"
    else:
        fmt = "bestvideo+bestaudio/best"

    opts = {
        "outtmpl": f"{save_dir}/%(title)s.%(ext)s",
        "progress_hooks":[hook]
    }

    if format_type == "mp3 (audio)":
        opts.update({
            "format":"bestaudio/best",
            "postprocessors":[{
                "key":"FFmpegExtractAudio",
                "preferredcodec":"mp3"
            }]
        })
    else:
        opts.update({
            "format":fmt,
            "merge_output_format":"mp4"
        })

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])

        progress.progress(1.0)
        st.success("ダウンロード完了")

    except Exception as e:
        st.error("失敗")
        st.error(e)
