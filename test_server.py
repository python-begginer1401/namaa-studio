from unittest import TestCase
from unittest.mock import Mock,patch
import os
from fastapi import HTTPException
from server import authorize,Lesson,submit,process
from pydantic import ValidationError

class ServerTest(TestCase):
    def test_access(self):
        with patch.dict(os.environ,FAMILY_TOKEN=''):
            with self.assertRaises(HTTPException):authorize(Mock(credentials=''))
        with patch.dict(os.environ,FAMILY_TOKEN='x'*32):
            authorize(Mock(credentials='x'*32))
            with self.assertRaises(HTTPException):authorize(Mock(credentials='incorrect'))

    def test_reject_unsafe_voice(self):
        with self.assertRaises(ValidationError):Lesson(text='lesson',voice='</voice>')

    @patch('server.storage')
    def test_submit(self,storage):
        bucket,queue=Mock(),Mock()
        storage.return_value=(bucket,queue)
        result=submit(Lesson(text='مرحبا'))
        queue.send_message.assert_called_once_with(result['id'])
        self.assertEqual(bucket.upload_blob.call_count,2)

    @patch('server.storage')
    def test_no_message(self,storage):
        queue=Mock()
        queue.receive_messages.return_value=[]
        storage.return_value=(Mock(),queue)
        process()
        queue.delete_message.assert_not_called()

    def test_arabic_document(self):
        import io,zipfile
        from documents import extract
        f=io.BytesIO()
        with zipfile.ZipFile(f,'w') as z:
            z.writestr('word/document.xml','<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:t>عليه السلام</w:t></w:p>')
        self.assertEqual(extract(f.getvalue(),'docx'),'عليه السلام')

    @patch('server.speak',return_value=b'audio')
    def test_only_opening_is_previewed(self,speech):
        from server import preview
        preview(Lesson(text='السلام عليكم. مرحبا بكم.'))
        speech.assert_called_once_with('السلام عليكم.','ar-SA-ZariyahNeural')
