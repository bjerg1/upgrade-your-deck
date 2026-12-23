"""Builds ../web/neu.html from style.css, kern.js and live.js. Run it after every change in this folder."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
read = lambda name: open(os.path.join(HERE, name), encoding="utf-8").read()
script = lambda name: "<script>" + read(name).replace("</script", "<\\/script") + "</script>"

page = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Deck display</title><style>'
        + read("style.css") + '</style></head><body><div id="stage" tabindex="0"><div id="screen"></div></div>' + script("kern.js") + script("live.js") + "</body></html>")
os.makedirs(os.path.join(HERE, "..", "web"), exist_ok=True)
with open(os.path.join(HERE, "..", "web", "neu.html"), "w", encoding="utf-8", newline="\n") as f:
    f.write(page)
print("web/neu.html built")
