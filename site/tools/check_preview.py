#!/usr/bin/env python3
"""Exercise the rendered review UI using an existing headless Chromium.

Requires Selenium (review tooling only). Start Chromium with a debugging port,
--allow-file-access-from-files, and a profile below ~/snap/chromium/common.
The shared build can be served over HTTP or built to that snap-readable path.
No scientific runs, manuscript edits or network publishing are performed.
"""
import argparse
import json
from pathlib import Path
import time

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--url', required=True)
    ap.add_argument('--debugger-address', default='127.0.0.1:9227')
    ap.add_argument('--driver', default='/snap/bin/chromium.chromedriver')
    ap.add_argument('--output', default='.agent-runtime/site-setup-2026-12-14')
    args = ap.parse_args()
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    options = webdriver.ChromeOptions()
    options.debugger_address = args.debugger_address
    browser = webdriver.Chrome(service=Service(args.driver), options=options)
    wait = WebDriverWait(browser, 10, poll_frequency=.05)
    report = {}
    try:
        browser.set_window_size(1500, 9000)
        browser.get(args.url)
        browser.execute_async_script('''const done=arguments[0];
            Promise.all([document.fonts.ready, MathJax.startup.promise]).then(()=>done(true));''')
        anchors = json.loads(Path('site/data/equation-anchors.json').read_text())['equations']
        mapped = [e for e in anchors if e['implementations']]
        wait.until(lambda b: b.execute_script('return document.querySelectorAll(".inspect.code").length') == len(mapped))
        report['layout'] = browser.execute_script('''const width=document.querySelector('article').getBoundingClientRect().width;
            return {article:width, blocks:document.querySelectorAll('.eqblock').length,
              code_notes:document.querySelectorAll('.inspect.code').length,
              run_notes:document.querySelectorAll('.inspect.repro').length,
              math_errors:[...document.querySelectorAll('[data-mjx-error],mjx-merror')].map(e=>e.textContent),
              widths:[...document.querySelectorAll('.eqblock')].map(e=>({label:e.id,
                width:e.querySelector('mjx-container > svg')?.getBoundingClientRect().width}))};''')
        assert report['layout']['blocks'] == len(anchors)
        assert not report['layout']['math_errors'], report['layout']['math_errors']
        assert all(e['width'] <= report['layout']['article'] + 1 for e in report['layout']['widths'])
        assert report['layout']['run_notes'] == 15
        browser.save_screenshot(str(out / 'manuscript.png'))
        # Every note and every implementation tab must expose the exact recorded
        # evaluation line. This also catches source files omitted from the build.
        tabs_checked = 0
        for equation in mapped:
            print('Checking', equation['label'], flush=True)
            browser.execute_script('document.getElementById(arguments[0]).querySelector(".inspect.code").click()', equation['label'])
            for index, implementation in enumerate(equation['implementations']):
                if len(equation['implementations']) > 1:
                    browser.execute_script('document.querySelectorAll(".inspector .tabs button")[arguments[0]].click()', index)
                def source_ready(b):
                    return b.execute_script('''const frame=document.querySelector('.inspector iframe');
                        const d=frame.contentDocument; if(!d) return false;
                        const path=d.querySelector('#path'), line=d.querySelector('.principal code');
                        return path?.textContent===arguments[0] && line?.textContent.trim()===arguments[1];''',
                        implementation['file'], implementation['anchor_text'])
                try:
                    wait.until(source_ready)
                except Exception as error:
                    actual = browser.execute_script("return document.querySelector('.inspector iframe').contentDocument?.body.innerText.slice(0,1200)")
                    raise AssertionError((equation['label'], index, implementation, actual)) from error
                tabs_checked += 1
        report['inspector'] = {'notes': len(mapped), 'implementation_tabs': tabs_checked, 'exact_source_lines': True}
        browser.save_screenshot(str(out / 'inspector.png'))
        browser.execute_script('document.querySelector(".inspector .close").click()')
        # Real 1-second hover and keyboard-focus popup timers. Capture the popup
        # without scrolling; snap Chromium otherwise produces blank captures.
        report['popups'] = {}
        for kind, selector in [('equation', 'a.eqref'), ('citation', '.cite a[href^="#"]'),
                               ('section', 'a[data-ref="sec"]')]:
            browser.execute_script('document.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true}))')
            browser.execute_script('document.querySelector(arguments[0]).dispatchEvent(new MouseEvent("mouseover",{bubbles:true}))', selector)
            time.sleep(.2)
            assert browser.execute_script('return document.getElementById("eqpop").hidden')
            wait.until(lambda b: b.execute_script('return !document.getElementById("eqpop").hidden'))
            report['popups'][kind] = browser.execute_script('return document.querySelector("#eqpop .eqpop-head").textContent')
            # Preserve the open state if capture-time resizing fires a hide.
            browser.execute_script('''const p=document.getElementById('eqpop');
                Object.defineProperty(p,'hidden',{configurable:true,get(){return false},set(v){}});''')
            browser.save_screenshot(str(out / ('popup-' + kind + '.png')))
            browser.execute_script('delete document.getElementById("eqpop").hidden')
        browser.execute_script('document.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true})); document.querySelector("a.eqref").focus({preventScroll:true})')
        wait.until(lambda b: b.execute_script('return !document.getElementById("eqpop").hidden'))
        report['popups']['keyboard_focus'] = True
        browser.execute_script('document.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true}))')
        # Every actual figure must open its SVG, carry its caption and zoom.
        report['figures'] = []
        labels = ['fig:sensitivity', 'fig:fc-cost', 'fig:bl', 'fig:periodic-displacement',
                  'fig:periodic-timing', 'fig:pressure-scaling']
        browser.set_window_size(1500, 1100)
        browser.execute_script('window.scrollTo(0,0)')
        for label in labels:
            browser.execute_script('window.preprintLightbox.open(document.getElementById(arguments[0]).closest(".figure"))', label)
            wait.until(lambda b: b.execute_script('return [...document.querySelectorAll(".lb-canvas img")].every(i=>i.complete&&i.naturalWidth>0)'))
            info = browser.execute_script('''return {label:arguments[0], sources:[...document.querySelectorAll('.lb-canvas img')].map(i=>i.src),
                caption:document.querySelector('.lb-caption').textContent.trim(), zoom:document.querySelector('.lb-zoom').textContent};''', label)
            assert info['caption'] and all(p.endswith('.svg') for p in info['sources'])
            browser.execute_script('document.querySelector(".lb-bar [data-z=in]").click()')
            assert browser.execute_script('return document.querySelector(".lb-zoom").textContent') != info['zoom']
            browser.save_screenshot(str(out / (label.replace(':', '-') + '.png')))
            browser.execute_script('window.preprintLightbox.close()')
            assert browser.execute_script('return document.querySelector(".lightbox").hidden')
            report['figures'].append(info)
        # RUN notes load recipes and their rendered Markdown in the inspector.
        browser.execute_script('document.querySelector(".inspect.repro").click()')
        wait.until(lambda b: b.execute_script('return document.querySelector(".inspector iframe").contentDocument?.querySelector("#readme h1")!=null'))
        report['reproduction_inspector'] = browser.execute_script('return document.querySelector(".inspector iframe").src')
        report['passed'] = True
    finally:
        (out / 'browser-checks.json').write_text(json.dumps(report, indent=2) + '\n')
        browser.quit()
    print(f'PASS: {len(mapped)} notes, {tabs_checked} implementation tabs, 15 RUN notes, all popup kinds, 6 SVG figure viewers, equation widths and MathJax')


if __name__ == '__main__':
    main()
