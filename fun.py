from pydbus import SessionBus
from pprint import pprint

bus = SessionBus()
player = bus.get(
    "org.mpris.MediaPlayer2.spotify",
    "/org/mpris/MediaPlayer2"
)

pprint(player.Metadata)

