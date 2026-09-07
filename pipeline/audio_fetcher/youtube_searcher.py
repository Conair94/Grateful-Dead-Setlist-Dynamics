"""Conservative candidate search and isolated recording downloads."""
import logging
import re
from pathlib import Path
import subprocess
import tempfile

from setlist.io import ROOT

logger = logging.getLogger(__name__)


def normalized(text):
    return ' '.join(re.findall(r'\w+', text.lower()))


def search_youtube_live(song_title, artist='Grateful Dead', top_n=3):
    import yt_dlp
    options = {'quiet': True, 'extract_flat': True, 'socket_timeout': 30, 'retries': 2}
    with yt_dlp.YoutubeDL(options) as downloader:
        data = downloader.extract_info(f'ytsearch20:{song_title} {artist} live', download=False)
    candidates = []
    for video in (data or {}).get('entries', []):
        if not video:
            continue
        title = normalized(video.get('title', ''))
        if normalized(song_title) not in title or normalized(artist) not in title:
            continue
        candidates.append({'id': video['id'], 'title': video['title'],
                           'link': f"https://www.youtube.com/watch?v={video['id']}",
                           'viewCount': video.get('view_count') or 0,
                           'artist_verified': False, 'recording_date': None,
                           'selection_method': 'artist_and_song_title_match_unverified'})
    # No artist-free fallback: a missing candidate is better than a wrong performer.
    candidates.sort(key=lambda v: (-v['viewCount'], v['id']))
    return candidates[:top_n]


def trim_audio(input_path):
    """Optional leading-silence trim, recorded explicitly by the coordinator."""
    input_path = Path(input_path)
    temp = input_path.with_name(input_path.stem + '_trimmed.wav')
    try:
        subprocess.run(['ffmpeg', '-y', '-i', str(input_path), '-af',
                        'silenceremove=start_periods=1:start_threshold=-35dB:start_silence=0.2',
                        str(temp)], check=True, capture_output=True, timeout=60)
        temp.replace(input_path)
        return True
    except (subprocess.SubprocessError, OSError):
        logger.warning('Leading-silence trim failed')
        return False
    finally:
        temp.unlink(missing_ok=True)


def download_audio(video_url, output_path, temp_dir=ROOT / 'data/temp'):
    import yt_dlp
    from urllib.parse import urlparse
    if urlparse(video_url).scheme not in ('http', 'https'):
        raise ValueError('Recording source must be an HTTP(S) URL')
    Path(temp_dir).mkdir(parents=True, exist_ok=True)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='download-', dir=temp_dir) as work:
        options = {'format': 'bestaudio/best', 'noplaylist': True, 'quiet': True,
                   'socket_timeout': 30, 'retries': 2,
                   'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'wav'}],
                   'outtmpl': str(Path(work) / 'recording.%(ext)s')}
        with yt_dlp.YoutubeDL(options) as downloader:
            downloader.extract_info(video_url, download=True)
        audio = Path(work) / 'recording.wav'
        if not audio.exists():
            raise ValueError('Download produced no single recording WAV')
        # Keep the original audio boundary by default; no undocumented trimming.
        audio.replace(output_path)
    return str(output_path)
