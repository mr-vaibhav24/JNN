"""Comparing the outside companies with our own models on 10 made-up complaints (JNN-069).

Only on the test site: the core server refuses it on the live site. Every company with a key is
compared, switched on or not, one sentence at a time, so the times are fair.
- Hearing: our voice says each sentence; each company's ears write down what they heard.
  Counted: the share of words heard wrongly, and the seconds.
- Voice: each company says each sentence; our ears hear it back. Counted: the words our ears
  could not get back (how clear the voice is), and the seconds to make the sound.
- Thinking: each company gets the sentence as a caller's first words. Counted: the seconds, the
  answers in Hindi letters, and whether it used only Neha's three tools. The answers are shown.
The test sounds come from our own voice, which may favour our own ears. So when the owner has
recorded the sentences in their own voice (/dev/companies), every company's ears hear those too.
The sentences are made up, so the results can be shown.
"""

import asyncio
import logging
import time
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

from agent.companies import Companies
from agent.neha import CATEGORIES, PROMPT, SAY, Model, ModelError
from agent.speech import SpeechError
from agent.tools import TOOLS, Company, tool_list
from agent.training import word_errors
from agent.trial import words
from agent.turns import Ears, Voice

log = logging.getLogger("uvicorn.error")
Part = Literal["ears", "voice", "brain"]
Sounds = Literal["computer", "owner"]
State = Literal["idle", "running", "done", "failed"]
NAMES = {"ours": "Our own", "sarvam": "Sarvam AI", "groq": "Groq"}

# The 10 made-up complaints of docs/OWNER.md, section 6, in Hindi letters.
SENTENCES = (
    "मेरी गली की स्ट्रीट लाइट तीन दिन से बंद है।",
    "हमारे मोहल्ले में कचरा नहीं उठ रहा, बहुत बदबू आ रही है।",
    "सीवर लाइन ब्लॉक हो गई है, पानी रोड पर आ रहा है।",
    "सड़क पर बड़ा गड्ढा है, कल एक स्कूटर गिर गया।",
    "पार्क में घास बहुत बढ़ गई है और झूले टूटे हैं।",
    "नल में गंदा पानी आ रहा है।",
    "मेरे घर के सामने आवारा कुत्ते बहुत हैं।",
    "नाली ओवरफ्लो हो रही है, मच्छर बहुत हो गए हैं।",
    "स्ट्रीट लाइट का पोल टेढ़ा हो गया है, गिर सकता है।",
    "दुकान वाले ने फुटपाथ घेर लिया है, चलने की जगह नहीं है।",
)


@dataclass
class Example:
    sentence: str
    got: str  # what was heard, heard back, or answered
    seconds: float
    tools: list[str] = field(default_factory=list)


@dataclass
class Row:
    part: Part
    who: str  # ours, sarvam or groq
    name: str
    model: str = ""
    sounds: Sounds = "computer"  # hearing: our voice's test sounds, or the owner's recordings
    tried: int = 0
    failed: int = 0
    seconds: float | None = None  # on average, for the sentences that worked
    wrong_words: float | None = None  # hearing and voice: share of words wrong, 0 to 1
    hindi: int | None = None  # thinking: answers mostly in Hindi letters
    own_tools: int | None = None  # thinking: answers that used only Neha's three tools
    note: str = ""
    examples: list[Example] = field(default_factory=list)


@dataclass
class Report:
    state: State = "idle"
    started_at: str | None = None
    finished_at: str | None = None
    sentences: int = len(SENTENCES)
    rows: list[Row] = field(default_factory=list)
    note: str = ""

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


# The English words of the test sentences, as the ears may write them in English letters.
# "street" heard for "स्ट्रीट" is right, so both count as the same word.
ENGLISH = {
    "street": "स्ट्रीट", "light": "लाइट", "sewer": "सीवर", "line": "लाइन", "block": "ब्लॉक",
    "road": "रोड", "scooter": "स्कूटर", "park": "पार्क", "overflow": "ओवरफ्लो", "pole": "पोल",
    "footpath": "फुटपाथ",
}  # fmt: skip


def same_words(text: str) -> list[str]:
    """The words, with an English word in English letters written as in the sentences."""
    return [ENGLISH.get(w, w) for w in words(text)]


def wrong_share(pairs: list[tuple[str, str]]) -> float | None:
    """Words heard wrongly out of the words said, without punctuation or capitals."""
    total = sum(len(words(said)) for said, _ in pairs)
    if not total:
        return None
    wrong = sum(word_errors(" ".join(same_words(h)), " ".join(same_words(s))) for s, h in pairs)
    return round(min(1.0, wrong / total), 3)


def in_hindi(text: str) -> bool:
    """More Hindi letters (with their vowel signs) than English ones."""
    hindi = sum("ऀ" <= c <= "ॿ" and c not in "।॥" for c in text)
    return hindi > sum(c.isascii() and c.isalpha() for c in text)


def greeting() -> str:
    hello = SAY["hi"]["hello"]
    return hello if isinstance(hello, str) else hello[0]


def finish(row: Row, times: list[float]) -> Row:
    if times:
        row.seconds = round(sum(times) / len(times), 2)
    return row


class Comparison:
    """One comparison at a time; the last report is kept until Neha restarts."""

    def __init__(
        self,
        ears: Ears | None,
        voice: Voice | None,
        model: Model | None,
        companies: Companies | None,
        sentences: tuple[str, ...] = SENTENCES,
    ) -> None:
        self._ears, self._voice, self._model = ears, voice, model
        self._companies, self._sentences = companies, sentences
        self.report = Report(sentences=len(sentences))
        self._task: asyncio.Task[None] | None = None

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    def start(
        self,
        chosen: list[Company],
        recorded: dict[int, bytes] | None = None,
        said: dict[int, str] | None = None,
    ) -> bool:
        """False if one is running already. `recorded`: the owner's sentences by number, 1 to 10;
        `said`: what the owner really said in some of them (people add words when they speak)."""
        if self.running:
            return False
        self.report = Report(
            state="running",
            started_at=datetime.now(UTC).isoformat(timespec="seconds"),
            sentences=len(self._sentences),
        )
        self._task = asyncio.create_task(self._run(chosen, recorded or {}, said or {}))
        return True

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)

    async def _run(
        self, chosen: list[Company], recorded: dict[int, bytes], said: dict[int, str]
    ) -> None:
        try:
            self.report.rows = await self.compare(chosen, recorded, said)
            self.report.state = "done"
        except Exception as error:  # the page shows that it failed; never a key
            log.warning("the comparison failed: %s", type(error).__name__)
            self.report.state, self.report.note = "failed", type(error).__name__
        self.report.finished_at = datetime.now(UTC).isoformat(timespec="seconds")

    async def compare(
        self,
        chosen: list[Company],
        recorded: dict[int, bytes] | None = None,
        said: dict[int, str] | None = None,
    ) -> list[Row]:
        made = self._companies
        owner = [  # counted against what the owner really said, when they typed it
            ((said or {}).get(n) or self._sentences[n - 1], sound)
            for n, sound in sorted((recorded or {}).items())
            if 1 <= n <= len(self._sentences)
        ]
        rows: list[Row] = []
        sounds: list[tuple[str, bytes]] = []
        if self._voice is None or self._ears is None:
            note = "Neha has no speech server here (JNN_SPEECH_URL), so only thinking is compared."
            self.report.note = note
        else:
            voice_row, sounds = await self._voice_row("ours", "", self._voice)
            rows.append(voice_row)
            for c in chosen:
                if c.part == "voice" and made is not None:
                    voice = made.voice([c])
                    if voice is not None:
                        rows.append((await self._voice_row(c.company, c.model, voice))[0])
            rows.append(await self._ears_row("ours", "", self._ears, sounds))
            for c in chosen:
                if c.part == "ears" and made is not None:
                    ears = made.ears([c])
                    if ears is not None:
                        rows.append(await self._ears_row(c.company, c.model, ears, sounds))
        if owner and self._ears is not None:  # a real voice: fairer to every company
            rows.append(await self._ears_row("ours", "", self._ears, owner, "owner"))
            for c in chosen:
                if c.part == "ears" and made is not None:
                    ears = made.ears([c])
                    if ears is not None:
                        rows.append(await self._ears_row(c.company, c.model, ears, owner, "owner"))
        if self._model is not None:
            rows.append(await self._brain_row("ours", "", self._model))
        else:
            rows.append(Row("brain", "ours", NAMES["ours"], note="no model set (JNN_LLM_URL)"))
        for c in chosen:
            if c.part == "brain" and made is not None:
                brain = made.brain([c])
                if brain is not None:
                    rows.append(await self._brain_row(c.company, c.model, brain))
        return sorted(rows, key=lambda r: (("ears", "voice", "brain").index(r.part), r.sounds))

    async def _voice_row(
        self, who: str, model: str, voice: Voice
    ) -> tuple[Row, list[tuple[str, bytes]]]:
        row = Row("voice", who, NAMES[who], model)
        assert self._ears is not None  # noqa: S101 checked by compare
        sounds: list[tuple[str, bytes]] = []
        pairs: list[tuple[str, str]] = []
        times: list[float] = []
        for sentence in self._sentences:
            row.tried += 1
            began = time.perf_counter()
            try:
                sound = await voice.speak(sentence, "hi")
                took = time.perf_counter() - began
                back = await self._ears.hear(sound, "hi")
            except SpeechError as error:
                row.failed += 1
                row.note = f"failed: {error}"
                continue
            times.append(took)
            sounds.append((sentence, sound))
            pairs.append((sentence, back))
            row.examples.append(Example(sentence, back, round(took, 2)))
        row.wrong_words = wrong_share(pairs)
        return finish(row, times), sounds

    async def _ears_row(
        self,
        who: str,
        model: str,
        ears: Ears,
        sounds: list[tuple[str, bytes]],
        whose: Sounds = "computer",
    ) -> Row:
        row = Row("ears", who, NAMES[who], model, whose)
        pairs: list[tuple[str, str]] = []
        times: list[float] = []
        if not sounds:
            row.note = "our voice made no test sounds"
        for sentence, sound in sounds:
            row.tried += 1
            began = time.perf_counter()
            try:
                heard = await ears.hear(sound, "hi")
            except SpeechError as error:
                row.failed += 1
                row.note = f"failed: {error}"
                continue
            took = time.perf_counter() - began
            times.append(took)
            pairs.append((sentence, heard))
            row.examples.append(Example(sentence, heard, round(took, 2)))
        row.wrong_words = wrong_share(pairs)
        return finish(row, times)

    async def _brain_row(self, who: str, model: str, brain: Model) -> Row:
        row = Row("brain", who, NAMES[who], model, hindi=0, own_tools=0)
        prompt = PROMPT.format(
            language="Hinglish (Hindi with common English words)",
            categories=", ".join(f"{c} ({n})" for c, n in CATEGORIES.items()),
        )
        times: list[float] = []
        for sentence in self._sentences:
            row.tried += 1
            messages = [
                {"role": "system", "content": prompt},
                {"role": "assistant", "content": greeting()},
                {"role": "user", "content": sentence},
            ]
            began = time.perf_counter()
            try:
                reply = await brain.ask(messages, tool_list())
            except ModelError as error:
                row.failed += 1
                row.note = f"failed: {error}"
                continue
            took = time.perf_counter() - began
            times.append(took)
            names = [c.name for c in reply.calls]
            shown = reply.words.strip() or " ".join(
                f"{c.name}({c.args[:120]})" for c in reply.calls
            )
            row.hindi = (row.hindi or 0) + in_hindi(reply.words)
            row.own_tools = (row.own_tools or 0) + all(n in TOOLS for n in names)
            row.examples.append(Example(sentence, shown[:400], round(took, 2), names))
        return finish(row, times)
