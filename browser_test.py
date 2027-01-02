from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in (390,820,1440):
        page=browser.new_page(viewport={'width':width,'height':900})
        errors=[]
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        page.goto(Path('dist/index.html').resolve().as_uri())
        page.wait_for_selector('#create textarea')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.set_input_files('#file',{'name':'test.txt','mimeType':'text/plain','buffer':'السلام عليكم'.encode()})
        page.wait_for_function('document.getElementById("script").value.length>0')
        assert '2' in page.inner_text('#count')
        from io import BytesIO
        import zipfile
        buf=BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            z.writestr('word/document.xml','<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:t>نماء</w:t></w:p>')
        page.set_input_files('#file',{'name':'test.docx','mimeType':'application/octet-stream','buffer':buf.getvalue()})
        page.wait_for_function('document.getElementById("script").value==="نماء"')
        assert not page.locator('dialog, #sample, #quiz, #score, #chapters, video[src]').count()
        assert page.locator('#privateMovie').is_hidden()
        assert page.locator('#file').count()==1
        page.click('#language')
        page.wait_for_selector('html[lang=en]')
        assert not errors,errors
        page.screenshot(path=f'layout-{width}.png',full_page=True)
        page.close()
    browser.close()

# Isolated origin and test-only credentials. No live family data in CI.
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page()
    def serve(route):
        from urllib.parse import urlsplit
        path=urlsplit(route.request.url).path
        if path=='/config.js':
            return route.fulfill(content_type='application/javascript',body="window.NAMAA_API='https://studio.test'")
        if path in ['/voices','/jobs']:
            if route.request.headers.get('authorization')!='Bearer '+'x'*43:
                return route.fulfill(status=403)
            return route.fulfill(json=['ar-SA-ZariyahNeural'] if path=='/voices' else [])
        return route.fulfill(path='dist/'+(path.lstrip('/') or 'index.html'))
    page.route('https://studio.test/**',serve)
    page.goto('https://studio.test/')
    assert not page.locator('input[type=password],form').count()
    assert page.is_disabled('#make')
    assert page.is_visible('#script')
    page.fill('#script','الصلاة. الصيام. مساعدة المحتاج.')
    page.wait_for_selector('svg[data-icon=mosque]')
    page.click('#nextScene')
    page.wait_for_selector('svg[data-icon=moon]')
    page.click('#nextScene')
    page.wait_for_selector('svg[data-icon=hands]')
    page.goto('https://studio.test/#join='+'y'*43)
    page.wait_for_function("document.querySelector('#notice').textContent.includes('الرابط الخاص')")
    assert page.is_hidden('#library')
    page.goto('https://studio.test/?en#join='+'x'*43)
    page.wait_for_selector('#logout')
    assert '#' not in page.url
    page.reload()
    page.wait_for_selector('#logout')
    page.click('#logout')
    page.wait_for_function("document.querySelector('#notice').textContent.includes('private link')")
    assert page.is_disabled('#make')
    browser.close()
