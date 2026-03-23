import streamlit as st
import yt_dlp
import os
from pathlib import Path

st.set_page_config(page_title="yt-dlp Downloader", layout="centered")

st.title("yt-dlp Streamlit Downloader")

url = st.text_input("動画 or プレイリスト URL")

col1,col2 = st.columns(2)

with col1:
    format_type = st.selectbox(
        "形式",
        ["video (mp4)", "audio (mp3)"]
    )

with col2:
    resolution = st.selectbox(
        "解像度",
        ["best", "1080p (Full HD)", "720p", "480p"]
    )

download_sub = st.checkbox("字幕をダウンロード")
download_thumb = st.checkbox("サムネ保存")

save_dir = st.text_input(
    "保存フォルダ",
    "downloads"
)

filename_template = st.text_input(
    "ファイル名テンプレ",
    "%(title)s"
)

progress_bar = st.progress(0)
status_text = st.empty()

def progress_hook(d):
    if d["status"] == "downloading":
        if "total_bytes" in d and d["total_bytes"] != 0:
            percent = d["downloaded_bytes"] / d["total_bytes"]
            progress_bar.progress(percent)
            status_text.text(f"{round(percent*100,1)}%")

if st.button("Download"):

    if not url:
        st.error("URL入れてね")
        st.stop()

    Path(save_dir).mkdir(parents=True, exist_ok=True)

    ydl_opts = {
        "outtmpl": f"{save_dir}/{filename_template}.%(ext)s",
        "progress_hooks":[progress_hook],
        "noplaylist": False,
    }

    if resolution == "1080p (Full HD)":
        video_format = "bestvideo[height<=1080]+bestaudio/best"
    elif resolution == "720p":
        video_format = "bestvideo[height<=720]+bestaudio/best"
    elif resolution == "480p":
        video_format = "bestvideo[height<=480]+bestaudio/best"
    else:
        video_format = "bestvideo+bestaudio/best"

    if format_type == "audio (mp3)":
        ydl_opts.update({
            "format":"bestaudio/best",
            "postprocessors":[{
                "key":"FFmpegExtractAudio",
                "preferredcodec":"mp3",
                "preferredquality":"192"
            }]
        })
    else:
        ydl_opts.update({
            "format":video_format,
            "merge_output_format":"mp4"
        })

    if download_sub:
        ydl_opts.update({
            "writesubtitles":True,
            "subtitleslangs":["ja","en"],
            "subtitlesformat":"srt"
        })

    if download_thumb:
        ydl_opts.update({
            "writethumbnail":True
        })

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

            if "entries" in info:
                st.write(f"{len(info['entries'])}件の動画を検出（プレイリスト）")

            thumb_url = info.get("thumbnail")

            if thumb_url:
                st.image(thumb_url)

            ydl.download([url])

        progress_bar.progress(1.0)
        st.success("完了")

    except Exception as e:
        st.error(str(e))
