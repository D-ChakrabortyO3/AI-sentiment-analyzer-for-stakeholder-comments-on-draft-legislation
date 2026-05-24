from langchain_core.documents import Document
from Model.loaders.base_loader import BaseDocumentLoader
from youtube_transcript_api import (
    NoTranscriptFound,
    TranscriptsDisabled,
    YouTubeTranscriptApi,
)
import urllib.parse as urlparse

class StakeholderYouTubeLoader(BaseDocumentLoader):
    """
    Loads transcripts from YouTube videos.
    Compatible with youtube-transcript-api v1.x (instance-based API).
    """
    def __init__(self, youtube_url: str):
        super().__init__(youtube_url)
        self.youtube_url = youtube_url
        # v1.x requires instantiation
        self._api = YouTubeTranscriptApi()

    def _get_video_id(self, url: str):
        """Extracts the video ID from a YouTube URL."""
        parsed_url = urlparse.urlparse(url)
        host = (parsed_url.hostname or "").lower()
        if host == 'youtu.be':
            return parsed_url.path.strip("/")
        if host in ('www.youtube.com', 'youtube.com', 'm.youtube.com'):
            if parsed_url.path == '/watch':
                p = urlparse.parse_qs(parsed_url.query)
                return p.get('v', [None])[0]
            if parsed_url.path.startswith('/embed/'):
                return parsed_url.path.split('/')[2]
            if parsed_url.path.startswith('/v/'):
                return parsed_url.path.split('/')[2]
            if parsed_url.path.startswith('/shorts/'):
                return parsed_url.path.split('/')[2]
        return None

    def _snippet_text(self, snippet) -> str:
        if isinstance(snippet, dict):
            return str(snippet.get("text", ""))
        return str(getattr(snippet, "text", ""))

    def load(self) -> list[Document]:
        video_id = self._get_video_id(self.youtube_url)
        if not video_id:
            raise ValueError(f"Could not extract video ID from URL: {self.youtube_url}")

        try:
            # v1.x: use instance method .list() instead of class method .list_transcripts()
            transcript_list = self._api.list(video_id)

            # Only fetch English transcripts — translation fallback produces garbled output
            try:
                transcript = transcript_list.find_transcript(['en', 'en-US', 'en-GB', 'en-CA', 'en-AU'])
            except NoTranscriptFound:
                raise ValueError(
                    "This video does not have an English transcript available. "
                    "Please try a video that has English captions or subtitles."
                )

            transcript_data = transcript.fetch()

            transcript_text = " ".join(
                self._snippet_text(chunk).strip()
                for chunk in transcript_data
                if self._snippet_text(chunk).strip()
            )
            if not transcript_text:
                raise ValueError("Transcript was fetched but contained no text.")

            return [Document(
                page_content=transcript_text,
                metadata={"source": self.youtube_url, "video_id": video_id},
            )]
        except TranscriptsDisabled:
            raise ValueError(
                "Transcripts are disabled for this video. "
                "The video owner has turned off captions."
            )
        except ValueError:
            raise  # re-raise our own clean error messages
        except Exception as e:
            raise ValueError(f"Error fetching YouTube transcript: {e}")
