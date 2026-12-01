import asyncio, os
import edge_tts

HERE = os.path.dirname(__file__)
TEXT = open(os.path.join(HERE, "narration.txt"), encoding="utf-8").read()
OUT = os.path.join(HERE, "audio", "narration.mp3")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

async def main():
    # Deep, restrained documentary voice; slightly slowed for gravity.
    comm = edge_tts.Communicate(TEXT, voice="en-GB-RyanNeural", rate="-3%", volume="+0%")
    await comm.save(OUT)
    print("saved", OUT, os.path.getsize(OUT))

asyncio.run(main())
