import asyncio
from contextlib import aclosing

import pytest
from aiohttp import web
from assist_live_client.models import TTSAudio
from assist_live_server.providers import openai_tts
from assist_live_server.providers.openai_tts import OpenAITTSError, OpenAITTSProvider

from .test_openai_tts import FORMAT, configured, parts, speech_server, wav_bytes
from .test_openai_tts import loopback_only as loopback_only


def test_cancelled_openai_stream_closes_sentence_iterator(monkeypatch):
    async def run():
        entered = asyncio.Event()
        closed = asyncio.Event()
        original_sentences = openai_tts.sentences

        async def monitor(text):
            try:
                async with aclosing(original_sentences(text)) as sentences:
                    async for sentence in sentences:
                        yield sentence
            finally:
                closed.set()

        text = parts("One. Two.")
        async with aclosing(monitor(text)) as sentences:
            monkeypatch.setattr(openai_tts, "sentences", lambda _: sentences)

            async def handler(request, count):
                entered.set()
                await release.wait()
                return web.Response(body=wav_bytes())

            release = asyncio.Event()
            async with speech_server(handler) as (url, _, _):
                factory = await configured(monkeypatch, url)
                provider = factory.tts("openai_tts")
                async with aclosing(provider.stream(text, "voice-a")) as stream:
                    assert await anext(stream) == FORMAT
                    task = asyncio.create_task(anext(stream))
                    try:
                        await asyncio.wait_for(entered.wait(), 10)
                        task.cancel()
                        with pytest.raises(asyncio.CancelledError):
                            await task
                        assert closed.is_set()
                    finally:
                        release.set()
                        if not task.done():
                            task.cancel()
                            await asyncio.gather(task, return_exceptions=True)

    asyncio.run(run())


def test_voice_name_accepts_exactly_128_ascii_characters(monkeypatch):
    async def run():
        name = "a" * 128
        monkeypatch.setenv("OPENAI_TTS_DEFAULT_VOICE", name)
        async with speech_server(voices=[name]) as (url, _, _):
            provider = await OpenAITTSProvider.load("", base_url=url)
            assert [voice.id for voice in provider.voices] == [name]

        async with speech_server(voices=[name, name + "b"]) as (url, _, _):
            provider = await OpenAITTSProvider.load("", base_url=url)
            assert [voice.id for voice in provider.voices] == [name]
            assert provider.invalid_voice_names_total == 1
            monkeypatch.setenv("OPENAI_TTS_DEFAULT_VOICE", name + "b")
            with pytest.raises(ValueError, match="voice configuration"):
                await OpenAITTSProvider.load("", base_url=url)

    asyncio.run(run())


def test_voice_catalog_accepts_exactly_256_names(monkeypatch):
    async def run():
        names = ["voice-a", *(f"voice-{i:03d}" for i in range(255, 0, -1))]
        async with speech_server(voices=names) as (url, _, _):
            factory = await configured(monkeypatch, url)
            provider = factory.tts("openai_tts")
            assert [voice.id for voice in provider.voices] == names

        async with speech_server(voices=[*names, "voice-extra"]) as (url, _, _):
            factory = await configured(monkeypatch, url)
            assert [voice.id for voice in factory.tts_voices] == ["voice-a"]

    asyncio.run(run())


def test_openai_pcm_accepts_exact_upper_wav_sample_rate(monkeypatch):
    sample = b"\x10\x00"

    async def handler(request, count):
        return web.Response(body=wav_bytes(rate=191999 + count, pcm=sample * 3840))

    async def run():
        async with speech_server(handler) as (url, _, _):
            factory = await configured(monkeypatch, url)
            provider = factory.tts("openai_tts")
            async with aclosing(provider.stream(parts("One."), "voice-a")) as stream:
                assert await anext(stream) == FORMAT
                assert await anext(stream) == TTSAudio(sample * 441)
            async with aclosing(provider.stream(parts("Two."), "voice-a")) as stream:
                assert await anext(stream) == FORMAT
                with pytest.raises(OpenAITTSError, match="openai_tts_bad_wav"):
                    await anext(stream)

    asyncio.run(run())


def test_resampler_high_rate_one_sample_returns_one_sample(monkeypatch):
    sample = b"\x10\x00"

    async def handler(request, count):
        return web.Response(body=wav_bytes(rate=96000, pcm=sample))

    async def run():
        async with speech_server(handler) as (url, _, _):
            factory = await configured(monkeypatch, url)
            provider = factory.tts("openai_tts")
            items = [item async for item in provider.stream(parts("One."), "voice-a")]
            assert [item for item in items if isinstance(item, TTSAudio)] == [
                TTSAudio(sample)
            ]

    asyncio.run(run())
