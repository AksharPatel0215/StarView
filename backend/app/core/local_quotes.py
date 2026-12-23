"""Offline, extractive answers. A small local model can break lexical ties."""
import asyncio
import json
from pathlib import Path
import re
from .retrieval import words
from .evidence import evidence_passages

MODEL_DIR = Path(__file__).resolve().parents[3] / 'local-model'
IGNORE = set('me give find define describe state why when where which do you we i work works example examples formula rule method according say says mean means calculate compute'.split())
LOCK = asyncio.Lock()


def has_model():
    return (MODEL_DIR/'model.gguf').is_file() and (MODEL_DIR/'node_modules/node-llama-cpp').is_dir()


async def choose(question, matches):
    async with LOCK:
        proc = await asyncio.create_subprocess_exec(
            'node', 'select.mjs', cwd=MODEL_DIR, stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        data = dict(question=question[:400], choices=[p['excerpt'][:350] for p in matches])
        try:
            output, _ = await asyncio.wait_for(proc.communicate(json.dumps(data).encode()), 40)
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()
        index = int(output.strip()) - 1
        if proc.returncode or not 0 <= index < len(matches):
            raise ValueError('Invalid selection')
        return matches[index]


async def quotes(retrieval, prompt, model):
    terms = set(words(prompt)) - IGNORE
    hits = [p for p in evidence_passages(retrieval)
            if terms and terms <= set(words(p['excerpt']))]
    hits.sort(key=lambda p: -len(terms.intersection(words(p['heading']))))
    result = dict(answer='I could not find a supporting passage in these notes.',
                  citations=[], sources=[], proposal=None, model=model)
    if not hits:
        return result
    passage = hits[0]
    label = 'Local excerpt'
    if model == 'Qwen local excerpts':
        try:
            passage = await choose(prompt, hits[:3])
            label = 'Local excerpt selected by Qwen'
        except (OSError, ValueError, asyncio.TimeoutError):
            label = 'Local excerpt (model unavailable)'
    source = {k: passage[k] for k in ('path','title','line_start','line_end','excerpt')}
    content = re.sub(r'\\(?:sub)*section\*?\{([^{}]*)\}', r'**\1**', source['excerpt'])
    result.update(sources=[source], citations=[source['path']],
                  answer=f"{label} [{source['path']}:{source['line_start']}]\n\n{content}")
    return result
