import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from app.services.note_agent import ask, ollama_status


class LocalQuotesTests(unittest.IsolatedAsyncioTestCase):
    async def test_offline_answers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            note = root / 'Example.tex'
            note.write_text('\\begin{document}\nBisection halves a bracket.\n\\end{document}\n')
            offline = dict(available=False, models=[], default_model='')
            with patch('app.services.note_agent.provider_status', AsyncMock(return_value=offline)), \
                 patch('app.services.note_agent.has_model', return_value=False):
                self.assertEqual((await ollama_status())['default_model'], 'Local excerpts')
                result = await ask(root, 'What is bisection?')
                self.assertIn('[Example.tex:2]', result['answer'])
                self.assertEqual(result['citations'], ['Example.tex'])
                self.assertEqual((await ask(root, 'What is photosynthesis?'))['sources'], [])
                with self.assertRaisesRegex(ValueError, 'read-only'):
                    await ask(root, 'Draft a note')
