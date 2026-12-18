import json
import re
import zipfile
from pathlib import Path
from opencc import OpenCC

ROOT = Path("/working_dir/c_a183d42a15d99739")
FINAL_JSON = ROOT / "user_uploaded_files/ttl=63d/user_uploaded/final.json"
EXT_ZIP = ROOT / "user_uploaded_files/ttl=63d/user_uploaded/JMDict_Extended-main.zip"
PREV_HTML = ROOT / "artifacts/file_generation/ttl=63d/intermediate/japanese_dictionary_app.html.prev"
OUT_HTML = ROOT / "artifacts/file_generation/ttl=63d/output/japanese_dictionary_app.html"

cc = OpenCC("s2twp")

CURATED_KEYS = {
    "図書館", "辞書", "経済", "方針", "雇用", "本", "言葉", "気になる",
    "(た)がる", "(～は) ～ことができます", "(～が)欲しいです", "(～は)～と言いました"
}

GEMINI_GRAMMAR_SUPPLEMENTS = {
    "~(の)ではないか": "〔書面語／委婉表達〕表示「難道不是……嗎？／是不是……呢？」，用於委婉提出自己的推測或意見。接續：動詞・形容詞簡體形＋（の）ではないか。",
    "~(よう)とする": "表示「正要……、打算……、試圖……」。接續：動詞意志形（～よう）＋とする。也可描述動作即將發生的瞬間。",
    "~、~、~、~と": "列舉多個名詞、句子或行為（有時帶「這樣、那樣」的總結感）。常見搭配如「～と～と（いった）」。",
    "~かい/~がい": "接在動詞連用形或名詞後，表示「做某事的價值、意義」。例如：生きがい（生存的意義）、やりがい（成就感／價值）。",
    "~かもね": "口語表達，為「～かもしれないね」的省略形式，表示「說不定……呢／也許……喔」，帶輕鬆推測與確認語氣。",
    "~くらい~/ぐらい【最低限度】": "表示舉出最低限度的標準，「至少……／哪怕……也好」。常與「くらいは」「くらいなら」連用。",
    "~くらいだ【强调程度】": "〔口語〕用於強調某種狀態或動作達到的程度，相當於「簡直到了……的地步／甚至……」。",
    "~こそ": "提示助詞，接在名詞、副詞或「～から」「～ば」後，表示強烈強調：「正是……、只有……才……」。",
    "~ことから": "表示判斷的依據或原因：「從……這一點來看／因為……而……」。接續：普通形＋ことから（名詞用「の／である」）。",
    "~ごとに": "接在表示時間、數量或名詞後，表示「每（隔）……」，也可以表示隨著某項變化另一方也同步變化。",
    "~さえ": "表示舉出極端例子：「連……都……」，暗示其他一般情況更是如此。常見搭配為「～さえ～ば」（只要……就……）。",
    "~じゃん/~じゃない/~じゃないの/~じゃないか": "〔口語〕用於向對方尋求確認、同意，或表達輕微的驚訝與發現：「不是……嗎？／這不挺……的嗎！」",
    "~すら": "表示舉出極端的例子，語氣比「さえ」更偏書面與強調：「連……都（沒有／不）……」。",
    "~ために/~ための": "表示原因、理由（後項多為非意志性結果）或目的：「為了……；因為……」。接續：動詞辭書形／名詞の＋ために。",
    "~たらいい": "用於給予建議、徵詢意見或表達希望：「要是……就好了；你應該……比較好」。接續：動詞た形＋らいい（ですか）。",
    "~た結果": "表示某個行為或變化進行後的最終結果：「……的結果」。接續：動詞た形／名詞の＋結果。",
    "~っけ/~だっけ": "〔口語〕用於回想過去的事情並自我確認或詢問對方：「來著？／我記得是不是……？」。",
    "~ており、~": "〔書面／自謙語〕「～ている」的鄭重／書面連接形式，用於正式文章或禮貌陳述中表達持續狀態並引出後句。",
    "~ては/~では": "表示「如果一直……的話（就會有不好的結果）」，或表示某種狀況反覆發生。後項常接消極評價。",
    "~ということだ/~とのことだ": "表示傳聞：「聽說……、據說……」。後者「とのことだ」較偏書面與正式轉述他人訊息。",
    "~というふうな/~というふうに": "表示舉例或樣態：「像那樣的……／以……這樣的方式」。",
    "~というものは/~ということは": "用於定義事物的本質、一般常識，或就某句話的內容提出總結與解釋：「所謂……就是……」。",
    "~というような/~というように": "用於舉出具體例子或說明內容的相似性：「像……這樣的／如同……一般」。",
    "~といったような/~といったように": "列舉代表性例子後加以概括：「諸如……之類的／像是……一樣」。",
    "~といっても": "表示轉折與限定：「雖說是……（但實際上並沒有想像中那樣）」。用來修正對方可能產生的過度印象。",
    "~とされる": "〔書面語〕表示社會上的一般認定、推測或被認為具有某種定位：「被認為是……／據說……」。",
    "~などという": "用於舉例，有時帶有輕蔑、不以為然或強調「竟然說出這種……」的語氣。",
    "~なら~、~なら~": "就特定話題或不同對象分別提出看法或對比：「如果是A的話……，如果是B的話……」。",
    "~なりに": "接續：名詞／動詞・形容詞普通形＋なりに（なりの）。表示「按照其自身相應的水準、方式」，常用於表達雖不完美但已盡其所能。",
    "~には~がある": "表示某種行為、現象或狀況背後具有特定原因、理由或目的：「之所以……是有……原因／用意的」。",
    "~のだろうか": "表達說話人內心的疑問、不確定或委婉推測：「難道真的……嗎？／究竟會不會……呢？」。",
    "~のに対して": "表示兩個事物或情況的鮮明對比：「相對於……、與……相反」。接續：普通形＋のに対して（な形容詞用な／である）。",
    "~のは間違いない": "表示說話人有高度把握的斷定：「毫無疑問……、肯定是……」。",
    "~ばいい": "用於提出建議、說明條件或表達希望：「只要……就可以了；最好……」。",
    "~ばかりだ": "接續動詞辭書形後，表示某種情況持續朝特定方向惡化或發展（多用於消極變化）：「一直……、越來越……」。",
    "~ばかりで(は)なく~": "接續：普通形（名詞直接接，な形容詞用な）＋ばかりで（は）なく。表示遞進關係：「不僅……而且還……」。",
    "~ほうがいいだろう": "表示較為委婉的建議或推測：「應該……會比較好吧／還是……妥當」。",
    "~まで【提出极端事例】": "舉出極端事例表示程度超出預期：「甚至連……都……」。",
    "~ゆえに/~ゆえの": "〔書面／正式語〕表示原因或理由：「因為……、由於……的緣故」。",
    "~よう【目的】": "〔書面語〕接續動詞意志形，省略「とする」，表達為了某個目的而採取行動：「為了……而……」。",
    "~ような~/~ように~": "表示舉例、比喻或希望的目標：「像……一樣的／如同……般／為了能……」。",
    "~を~にした~/~を~とした~": "表示以某事物為對象、基礎、立場或主題：「把……當作……／以……為……」。",
    "~を占める": "表示在整體中所佔的比例、位置或份額：「佔據……、佔……比例」。",
    "~を問わず": "〔書面語〕表示不拘、無論某種條件或差異：「不分……、無論……都……」。例如：年齢を問わず（不論年齡）。",
    "~を超す": "表示在數量、金額、時間或程度等數值上超越基準：「超過……、突破……」。",
    "~一方、~": "用於對比兩種相反或並行的情況，也可表示同時進行：「一方面……另一方面……」。",
    "~一方だ": "接在變化類動詞辭書形後，表示趨勢持續不斷發展（常見於消極變化，如增加、減少、惡化）：「越來越……、不斷……」。",
    "~予定だ": "表示事先規劃好的行程或計畫：「預定要……、計畫……」。接續：動詞辭書形／名詞の＋予定だ。",
    "~以上に": "表示與……相比更甚、超出預期程度：「比……更……、超過……以上」。",
    "一类形容词谓语形式的简体形": "一類形容詞（い形容詞）謂語簡體變化表：\n現在肯定：～い\n現在否定：～くない\n過去肯定：～かった\n過去否定：～くなかった",
    "二类形容词谓语形式的简体形": "二類形容詞（な形容詞）謂語簡體變化表：\n現在肯定：～だ\n現在否定：～ではない（口語：じゃない）\n過去肯定：～だった\n過去否定：～ではなかった（口語：じゃなかった）",
    "名词谓语形式的简体形": "名詞謂語簡體變化表：\n現在肯定：～だ\n現在否定：～ではない（口語：じゃない）\n過去肯定：～だった\n過去否定：～ではなかった（口語：じゃなかった）",
}

KEY_DISPLAY_FIXES = {
    "一类形容词谓语形式的简体形": "一類形容詞謂語形式的簡體形",
    "二类形容词谓语形式的简体形": "二類形容詞謂語形式的簡體形",
    "名词谓语形式的简体形": "名詞謂語形式的簡體形",
}

# Load Wadoku pitch accent DB from JMDict_Extended-main.zip
with zipfile.ZipFile(EXT_ZIP, "r") as z:
    with z.open("JMDict_Extended-main/data/wadoku_pitchdb.json") as f:
        pitchdb = json.load(f)

by_hira = {}
for pk, pinfo in pitchdb.items():
    for h in (pinfo.get("hira") or []):
        if h and h not in by_hira:
            by_hira[h] = pinfo

def kata_to_hira(s: str) -> str:
    return "".join(
        chr(ord(ch) - 0x60) if 0x30A1 <= ord(ch) <= 0x30F6 else ch
        for ch in s
    )

def lookup_pitch(kanji: str, kana: str):
    info = pitchdb.get(kanji)
    if not info and kana:
        h = kata_to_hira(kana)
        info = by_hira.get(h) or by_hira.get(kana)
    if not info:
        return "", ""
    acc = (info.get("acc_patts") or [""])[0]
    zo = (info.get("zo_patts") or [""])[0]
    # Keep first reading's pattern when comma-separated for clean compact display
    acc = str(acc).split(",")[0].strip() if acc else ""
    zo = str(zo).split(",")[0].strip() if zo else ""
    return acc, zo

kana_re = re.compile(r'^[（(]([^）)]+)[）)]\s*')
trailing_pitch = re.compile(r'[\s0-9①②③④⑤⑥⑦⑧⑨⑩⓪◎]+$')

def parse_entry(k: str, v: str):
    k_str = str(k).strip()
    v_str = str(v).strip().replace("\\n", "\n")
    display_key = KEY_DISPLAY_FIXES.get(k_str, k_str)

    if k_str in GEMINI_GRAMMAR_SUPPLEMENTS:
        return [display_key, "", 2, GEMINI_GRAMMAR_SUPPLEMENTS[k_str], 1, "", ""]

    kana = ""
    gloss = v_str
    m = kana_re.match(v_str)
    if m:
        candidate = m.group(1).strip()
        if re.search(r'[\u3040-\u30ff]', candidate):
            cleaned_kana = trailing_pitch.sub('', candidate).strip()
            if cleaned_kana:
                kana = cleaned_kana
                after = v_str[m.end():].strip()
                if after:
                    gloss = after

    gloss_tw = cc.convert(gloss)
    acc, zo = lookup_pitch(k_str, kana)

    if (
        (k_str.startswith(("～", "~", "(", "（", "V", "N", "A")) and (
            "～" in k_str or "~" in k_str or "です" in k_str or "ます" in k_str or "がる" in k_str
        ))
        or (re.match(r'^～.+', k_str) and any(x in v_str for x in ("接", "前接", "表示", "用于")))
    ):
        type_code = 2
    elif "。" in k_str or (len(k_str) >= 6 and any(x in k_str for x in ("です", "ます", "ください", "ません"))):
        type_code = 1
    else:
        type_code = 0

    return [display_key, kana, type_code, gloss_tw, 0, acc, zo]


with open(FINAL_JSON, "r", encoding="utf-8") as f:
    raw_dict = json.load(f)

packed = []
skipped = 0
gemini_count = 0
pitch_matched = 0
counts = {0: 0, 1: 0, 2: 0}
for k, v in raw_dict.items():
    k_str = str(k).strip()
    if k_str in CURATED_KEYS:
        skipped += 1
        continue
    row = parse_entry(k_str, v)
    packed.append(row)
    counts[row[2]] += 1
    if row[4] == 1:
        gemini_count += 1
    if row[5]:
        pitch_matched += 1

# Match pitch for curated entries too
curated_pitch = {}
curated_kana_map = {
    "図書館": "としょかん", "辞書": "じしょ", "経済": "けいざい", "方針": "ほうしん",
    "雇用": "こよう", "本": "ほん", "言葉": "ことば", "気になる": "きになる"
}
curated_matched = 0
for ck, ckana in curated_kana_map.items():
    acc, zo = lookup_pitch(ck, ckana)
    if acc:
        curated_pitch[ck] = [acc, zo]
        curated_matched += 1

total_pitch = pitch_matched + curated_matched
print(f"Loaded {len(raw_dict)} entries; skipped {skipped} curated overlaps; packed {len(packed)}.")
print(f"Gemini grammar supplements: {gemini_count}")
print(f"Pitch accent matched: {total_pitch} / 12716 ({total_pitch/12716*100:.1f}%)")
print(f"Packed type counts -> word: {counts[0]}, phrase: {counts[1]}, grammar: {counts[2]}")

packed_json = json.dumps(packed, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
curated_pitch_json = json.dumps(curated_pitch, ensure_ascii=False, separators=(",", ":"))

html = PREV_HTML.read_text(encoding="utf-8")

# 1. Update STORAGE_KEY
html = html.replace(
    'const STORAGE_KEY = "jp_dict_preview_state_v1";',
    'const STORAGE_KEY = "jp_dict_preview_state_v2";\nconst LEGACY_STORAGE_KEY = "jp_dict_preview_state_v1";\nconst PAGE_SIZE = 24;\nconst TYPE_MAP = ["word", "phrase", "grammar"];'
)

# 2. Add pagination container
old_dict_end = '<div id="dict-results" class="grid grid-cols-1 md:grid-cols-2 gap-4"></div>\n  </section>'
new_dict_end = (
    '<div id="dict-results" class="grid grid-cols-1 md:grid-cols-2 gap-4"></div>\n'
    '    <div id="dict-pagination" class="hidden flex flex-wrap items-center justify-between gap-3 bg-white rounded-2xl border border-slate-200 px-4 py-3 text-sm"></div>\n'
    '  </section>'
)
assert old_dict_end in html
html = html.replace(old_dict_end, new_dict_end, 1)

# 3. Update I18N
html = html.replace(
    'statsFmt: (shown, total) => `顯示 ${shown} / ${total} 筆（含範例資料與核准投稿）`,',
    f'statsFmt: (shown, total, start, end) => shown === 0 ? `找到 0 / 共 ${{total.toLocaleString()}} 筆` : `顯示第 ${{start.toLocaleString()}}–${{end.toLocaleString()}} 筆，符合 ${{shown.toLocaleString()}} / 共 ${{total.toLocaleString()}} 筆（已對應 {total_pitch:,} 筆重音）`,\n'
    '    pageInfoFmt: (p, tp) => `第 ${p} / ${tp} 頁`,\n'
    '    btnPagePrev: "上一頁",\n'
    '    btnPageNext: "下一頁",\n'
    '    geminiBadge: "Gemini 補完",\n'
    '    pitchPrefix: "重音 ",\n'
    '    btnJumpTop: "回到頂部",'
)
html = html.replace(
    'statsFmt: (shown, total) => `Showing ${shown} / ${total} entries (seed + approved)`,',
    f'statsFmt: (shown, total, start, end) => shown === 0 ? `0 of ${{total.toLocaleString()}} entries matched` : `Showing ${{start.toLocaleString()}}–${{end.toLocaleString()}} of ${{shown.toLocaleString()}} matched (${{total.toLocaleString()}} total, {total_pitch:,} with pitch accent)`,\n'
    '    pageInfoFmt: (p, tp) => `Page ${p} / ${tp}`,\n'
    '    btnPagePrev: "Previous",\n'
    '    btnPageNext: "Next",\n'
    '    geminiBadge: "Gemini Note",\n'
    '    pitchPrefix: "Pitch ",\n'
    '    btnJumpTop: "Top",'
)
html = html.replace(
    'toastImportFail: "JSON 格式無法辨識，請提供詞條陣列。",',
    'toastImportFail: "JSON 格式無法辨識，請提供詞條陣列或 final.json 鍵值物件。",'
)
html = html.replace(
    'toastImportFail: "Unrecognized JSON format. Please provide an array of entries.",',
    'toastImportFail: "Unrecognized JSON format. Provide an entry array or a final.json key-value object.",'
)
html = html.replace(
    'footerAttr: "資料來源與授權：JMdict（EDRDG License）、jmdict-simplified（MIT / CC BY-SA 4.0）、Japanese-Chinese-thesaurus（The Unlicense，含文法種子）、新聞來源 NHK ONE ニュース。",',
    f'footerAttr: "資料來源與授權：Japanese-Chinese-thesaurus / final.json（The Unlicense，12,716 筆經 OpenCC s2twp 轉繁中，含 {gemini_count} 筆 Gemini 補完文法）、重音資料 JMDict_Extended / wadoku_pitchdb.json（anki_add_pitch，MIT License，已對應 {total_pitch:,} 筆）、JMdict（EDRDG License）、新聞來源 NHK ONE ニュース。",'
)
html = html.replace(
    'footerAttr: "Sources & Licenses: JMdict (EDRDG License), jmdict-simplified (MIT / CC BY-SA 4.0), Japanese-Chinese-thesaurus (The Unlicense), News from NHK ONE ニュース.",',
    f'footerAttr: "Sources & Licenses: Japanese-Chinese-thesaurus / final.json (The Unlicense, 12,716 zh-TW entries + {gemini_count} Gemini grammar notes), Pitch accent from JMDict_Extended / wadoku_pitchdb.json (anki_add_pitch, MIT License, {total_pitch:,} matched), JMdict (EDRDG License), News from NHK ONE ニュース.",'
)
html = html.replace(
    'footerNote: "註：此為瀏覽器端互動預覽原型，無法直接連線至私有後端資料庫或即時抓取 NHK RSS；正式版將依 AGENTS.md 改為前後端分離與 SQLite／PostgreSQL 架構。"',
    'footerNote: "註：JMDict_Extended-main.zip 內含的是高低重音資料（wadoku_pitchdb.json），不含錄音檔；因此發音按鈕仍使用瀏覽器內建日語語音合成（Web Speech API, ja-JP）。正式版將依 AGENTS.md 透過後端 AudioService 接軌音檔或雲端 TTS。"'
)
html = html.replace(
    'footerNote: "Note: This is a browser-only interactive preview and cannot connect to a private backend server or poll NHK RSS live. Production follows the separated architecture in AGENTS.md."',
    'footerNote: "Note: JMDict_Extended-main.zip provides pitch-accent data (wadoku_pitchdb.json) rather than audio recordings. Audio playback uses the browser built-in Web Speech API (ja-JP); production can wire audio files or TTS via AudioService."'
)

html = html.replace(
    'brandSub: "JMdict 雙語學習原型",',
    f'brandSub: "12,716 筆繁中詞庫｜{total_pitch:,} 筆重音",'
)
html = html.replace(
    'brandSub: "JMdict Bilingual Prototype",',
    f'brandSub: "12,716 zh-TW entries | {total_pitch:,} pitch accents",'
)
html = html.replace(
    '<div id="brand-sub" class="text-xs text-slate-500 hidden sm:block truncate">JMdict 雙語學習原型</div>',
    f'<div id="brand-sub" class="text-xs text-slate-500 hidden sm:block truncate">12,716 筆繁中詞庫｜{total_pitch:,} 筆重音</div>'
)
html = html.replace('newsCat5: "経済 (cat5)",', 'newsCat5: "經濟 (cat5)",')
html = html.replace('catLabel: "経済",', 'catLabel: "經濟",')

# 4. Insert RAW_FINAL_ENTRIES & CURATED_PITCH & helper
target_anchor = '// Grounded sample NHK headlines seen in verified search results earlier'
assert target_anchor in html

raw_block = f"""// Pitch accents matched from JMDict_Extended-main.zip / data/wadoku_pitchdb.json
const CURATED_PITCH = {curated_pitch_json};
// Compact tuple format: [kanji, kana, typeCode (0=word,1=phrase,2=grammar), glossZhTW, isGeminiSupplement (0|1), pitchAcc, pitchZo]
const RAW_FINAL_ENTRIES = {packed_json};

function renderPitchHtml(pitchAcc, pitchZo, prefix, dark) {{
  if (!pitchAcc && !pitchZo) return "";
  const pillCls = dark
    ? "bg-teal-900/70 text-teal-200 border border-teal-700"
    : "bg-slate-100 text-slate-700 border border-slate-200";
  const zoCls = dark ? "text-teal-300/90" : "text-slate-500";
  const zoHtml = pitchZo ? `<span class="font-mono text-[11px] tracking-wider ${{zoCls}}">${{esc(pitchZo)}}</span>` : "";
  return `<span class="inline-flex items-center gap-1.5 flex-wrap">
    <span class="px-1.5 py-0.5 rounded text-[11px] font-semibold ${{pillCls}}">${{esc(prefix + pitchAcc)}}</span>
    ${{zoHtml}}
  </span>`;
}}

function buildBaseEntries() {{
  const out = DEFAULT_ENTRIES.map(e => {{
    const p = CURATED_PITCH[e.kanji] || ["", ""];
    return {{
      ...e,
      pitch: p[0],
      zo: p[1],
      gloss: {{ ...(e.gloss || {{}}) }},
      xref: Array.isArray(e.xref) ? [...e.xref] : []
    }};
  }});
  for (let i = 0; i < RAW_FINAL_ENTRIES.length; i++) {{
    const row = RAW_FINAL_ENTRIES[i];
    const isGemini = row[4] === 1;
    out.push({{
      id: "fn-" + i,
      type: TYPE_MAP[row[2]] || "word",
      kanji: row[0],
      kana: row[1],
      common: false,
      jlpt: "",
      pos: "",
      pitch: row[5] || "",
      zo: row[6] || "",
      gloss: {{ "zh-TW": row[3], "en": "" }},
      note: "",
      xref: [],
      source: isGemini ? "jc-thesaurus + Gemini 補完" : "jc-thesaurus (final.json 繁中化)"
    }});
  }}
  return out;
}}

{target_anchor}"""

html = html.replace(target_anchor, raw_block, 1)

# 5. Delta-based localStorage state
old_state_block = """const DEFAULT_STATE = {
  locale: "zh-TW",
  tab: "dict",
  search: "",
  typeFilter: "all",
  jlptFilter: "all",
  newsFilter: "all",
  adminFilter: "pending",
  cardIndex: 0,
  cardFlipped: false,
  entries: DEFAULT_ENTRIES,
  starred: ["jmd-1342560", "jmd-1290510", "grm-koto-ga-dekiru"],
  mastered: ["jmd-1342560"],
  submissions: [
    {
      id: "sub-demo-1",
      kind: "edit",
      targetId: "jmd-1517730",
      type: "word",
      kanji: "方針",
      kana: "ほうしん",
      jlpt: "N2",
      locale: "zh-TW",
      beforeGloss: "",
      afterGloss: "方針、政策、計畫",
      note: "補充 NHK 經濟新聞常見詞的繁體中文釋義",
      status: "pending",
      createdAt: "2026-12-18 17:50"
    }
  ]
};

function loadState() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      return { ...DEFAULT_STATE, ...parsed };
    }
  } catch (e) {}
  return JSON.parse(JSON.stringify(DEFAULT_STATE));
}

function saveState() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({
      locale: state.locale,
      entries: state.entries,
      starred: state.starred,
      mastered: state.mastered,
      submissions: state.submissions
    }));
  } catch (e) {}
}

let state = loadState();
let toastTimer = null;"""

new_state_block = """const DEFAULT_SUBMISSIONS = [
  {
    id: "sub-demo-1",
    kind: "edit",
    targetId: "jmd-1517730",
    type: "word",
    kanji: "方針",
    kana: "ほうしん",
    jlpt: "N2",
    locale: "zh-TW",
    beforeGloss: "",
    afterGloss: "方針、政策、計畫",
    note: "補充 NHK 經濟新聞常見詞的繁體中文釋義",
    status: "pending",
    createdAt: "2026-12-18 17:50"
  }
];

function applyDeltasToEntries(customEntries, entryOverrides) {
  const base = buildBaseEntries();
  const byId = new Map();
  for (let i = 0; i < base.length; i++) byId.set(base[i].id, base[i]);

  if (entryOverrides && typeof entryOverrides === "object") {
    Object.keys(entryOverrides).forEach(id => {
      const target = byId.get(id);
      const ov = entryOverrides[id];
      if (target && ov) {
        if (ov.gloss && typeof ov.gloss === "object") {
          target.gloss = { ...target.gloss, ...ov.gloss };
        }
        if (ov.jlpt) target.jlpt = ov.jlpt;
        if (ov.kana) target.kana = ov.kana;
        if (ov.source) target.source = ov.source;
      }
    });
  }

  const customs = Array.isArray(customEntries) ? customEntries : [];
  return [...customs, ...base];
}

function loadState() {
  const defaults = {
    locale: "zh-TW",
    tab: "dict",
    search: "",
    typeFilter: "all",
    jlptFilter: "all",
    newsFilter: "all",
    adminFilter: "pending",
    page: 1,
    cardIndex: 0,
    cardFlipped: false,
    starred: ["jmd-1342560", "jmd-1290510", "grm-koto-ga-dekiru"],
    mastered: ["jmd-1342560"],
    submissions: JSON.parse(JSON.stringify(DEFAULT_SUBMISSIONS)),
    customEntries: [],
    entryOverrides: {}
  };
  let saved = null;
  try {
    const raw = localStorage.getItem(STORAGE_KEY) || localStorage.getItem(LEGACY_STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      saved = {
        locale: parsed.locale || defaults.locale,
        starred: Array.isArray(parsed.starred) ? parsed.starred : defaults.starred,
        mastered: Array.isArray(parsed.mastered) ? parsed.mastered : defaults.mastered,
        submissions: Array.isArray(parsed.submissions) ? parsed.submissions : defaults.submissions,
        customEntries: Array.isArray(parsed.customEntries) ? parsed.customEntries : [],
        entryOverrides: (parsed.entryOverrides && typeof parsed.entryOverrides === "object") ? parsed.entryOverrides : {}
      };
    }
  } catch (e) {}

  const merged = saved ? { ...defaults, ...saved } : defaults;
  merged.entries = applyDeltasToEntries(merged.customEntries, merged.entryOverrides);
  return merged;
}

function saveState() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({
      locale: state.locale,
      starred: state.starred,
      mastered: state.mastered,
      submissions: state.submissions,
      customEntries: state.customEntries,
      entryOverrides: state.entryOverrides
    }));
  } catch (e) {}
}

let state = loadState();
let toastTimer = null;
let searchTimer = null;"""

assert old_state_block in html
html = html.replace(old_state_block, new_state_block, 1)

# 6. Update renderDict with pagination, Gemini badge, and pitch accent display
old_stats_and_render = """  document.getElementById("dict-stats").textContent = tr.statsFmt(filtered.length, state.entries.length);

  const container = document.getElementById("dict-results");
  if (filtered.length === 0) {
    container.innerHTML = `<div class="md:col-span-2 bg-white rounded-2xl border border-dashed border-slate-300 p-10 text-center space-y-3">
      <p class="text-slate-600 text-sm">${esc(tr.noResults)}</p>
      <button type="button" id="empty-contrib-btn" class="px-4 py-2 rounded-xl bg-teal-700 text-white text-sm font-medium">${esc(tr.btnNewEntry)}</button>
    </div>`;
    const btn = document.getElementById("empty-contrib-btn");
    if (btn) btn.addEventListener("click", () => {
      openContributeForEntry(null);
      document.getElementById("f-kanji").value = state.search.trim();
    });
    return;
  }

  container.innerHTML = filtered.map(e => {"""

new_stats_and_render = """  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  if (state.page > totalPages) state.page = totalPages;
  if (state.page < 1) state.page = 1;
  const startIdx = (state.page - 1) * PAGE_SIZE;
  const endIdx = Math.min(filtered.length, startIdx + PAGE_SIZE);
  const pageItems = filtered.slice(startIdx, endIdx);

  document.getElementById("dict-stats").textContent = tr.statsFmt(filtered.length, state.entries.length, filtered.length ? startIdx + 1 : 0, endIdx);

  const container = document.getElementById("dict-results");
  const pager = document.getElementById("dict-pagination");
  if (filtered.length === 0) {
    pager.classList.add("hidden");
    pager.innerHTML = "";
    container.innerHTML = `<div class="md:col-span-2 bg-white rounded-2xl border border-dashed border-slate-300 p-10 text-center space-y-3">
      <p class="text-slate-600 text-sm">${esc(tr.noResults)}</p>
      <button type="button" id="empty-contrib-btn" class="px-4 py-2 rounded-xl bg-teal-700 text-white text-sm font-medium">${esc(tr.btnNewEntry)}</button>
    </div>`;
    const btn = document.getElementById("empty-contrib-btn");
    if (btn) btn.addEventListener("click", () => {
      openContributeForEntry(null);
      document.getElementById("f-kanji").value = state.search.trim();
    });
    return;
  }

  container.innerHTML = pageItems.map(e => {"""

assert old_stats_and_render in html
html = html.replace(old_stats_and_render, new_stats_and_render, 1)

html = html.replace(
    '${e.jlpt ? `<span class="px-2 py-0.5 rounded-md text-xs font-semibold bg-teal-50 text-teal-800">${esc(tr.jlptRefPrefix + e.jlpt)}</span>` : ""}',
    '${e.jlpt ? `<span class="px-2 py-0.5 rounded-md text-xs font-semibold bg-teal-50 text-teal-800">${esc(tr.jlptRefPrefix + e.jlpt)}</span>` : ""}\n              ${e.source && e.source.includes("Gemini 補完") ? `<span class="px-2 py-0.5 rounded-md text-xs font-medium bg-sky-50 text-sky-700">${esc(tr.geminiBadge)}</span>` : ""}'
)
html = html.replace(
    '${e.kana ? `<div class="text-sm text-teal-700 jp mt-0.5">${esc(e.kana)}</div>` : ""}',
    '${(e.kana || e.pitch) ? `<div class="flex flex-wrap items-center gap-2 mt-1">${e.kana ? `<span class="text-sm text-teal-700 jp">${esc(e.kana)}</span>` : ""}${renderPitchHtml(e.pitch, e.zo, tr.pitchPrefix, false)}</div>` : ""}'
)
html = html.replace(
    '<p class="mt-3 text-sm sm:text-base text-slate-800 leading-relaxed">${esc(displayedGloss)}</p>',
    '<p class="mt-3 text-sm sm:text-base text-slate-800 leading-relaxed whitespace-pre-line">${esc(displayedGloss)}</p>'
)

# Also show pitch accent on back of flashcard
html = html.replace(
    '${cur.kana ? `<div class="text-lg text-teal-300 jp mb-2">${esc(cur.kana)}</div>` : ""}',
    '${(cur.kana || cur.pitch) ? `<div class="flex flex-wrap items-center justify-center gap-2 mb-2">${cur.kana ? `<span class="text-lg text-teal-300 jp">${esc(cur.kana)}</span>` : ""}${renderPitchHtml(cur.pitch, cur.zo, tr.pitchPrefix, true)}</div>` : ""}'
)

old_render_dict_end = """      <div class="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between gap-2 text-xs text-slate-400">
        <span class="truncate">${esc(e.source || "community")}</span>
        <button type="button" data-edit="${esc(e.id)}" class="shrink-0 text-teal-700 hover:text-teal-900 font-medium">${esc(tr.btnSuggestEdit)}</button>
      </div>
    </article>`;
  }).join("");
}"""

new_render_dict_end = """      <div class="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between gap-2 text-xs text-slate-400">
        <span class="truncate">${esc(e.source || "community")}</span>
        <button type="button" data-edit="${esc(e.id)}" class="shrink-0 text-teal-700 hover:text-teal-900 font-medium">${esc(tr.btnSuggestEdit)}</button>
      </div>
    </article>`;
  }).join("");

  if (totalPages > 1) {
    pager.classList.remove("hidden");
    pager.innerHTML = `
      <span class="text-slate-600 font-medium">${esc(tr.pageInfoFmt(state.page, totalPages))}</span>
      <div class="flex items-center gap-2">
        <button type="button" id="page-prev" ${state.page <= 1 ? "disabled" : ""} class="px-3.5 py-1.5 rounded-lg border border-slate-300 bg-white font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed transition">${esc(tr.btnPagePrev)}</button>
        <button type="button" id="page-next" ${state.page >= totalPages ? "disabled" : ""} class="px-3.5 py-1.5 rounded-lg border border-slate-300 bg-white font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed transition">${esc(tr.btnPageNext)}</button>
        <button type="button" id="page-top" class="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-medium transition">${esc(tr.btnJumpTop)}</button>
      </div>
    `;
    document.getElementById("page-prev").addEventListener("click", () => {
      if (state.page > 1) { state.page--; renderDict(); window.scrollTo({ top: 0, behavior: "smooth" }); }
    });
    document.getElementById("page-next").addEventListener("click", () => {
      if (state.page < totalPages) { state.page++; renderDict(); window.scrollTo({ top: 0, behavior: "smooth" }); }
    });
    document.getElementById("page-top").addEventListener("click", () => {
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  } else {
    pager.classList.add("hidden");
    pager.innerHTML = "";
  }
}"""

assert old_render_dict_end in html
html = html.replace(old_render_dict_end, new_render_dict_end, 1)

# 7. Debounce search input & reset page on search/filter/xref/news lookup
html = html.replace(
    """document.getElementById("search-input").addEventListener("input", (e) => {
  state.search = e.target.value;
  renderDict();
});
document.getElementById("search-clear").addEventListener("click", () => {
  state.search = "";
  renderDict();
});""",
    """document.getElementById("search-input").addEventListener("input", (e) => {
  state.search = e.target.value;
  state.page = 1;
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => renderDict(), 140);
});
document.getElementById("search-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    clearTimeout(searchTimer);
    state.search = e.target.value;
    state.page = 1;
    renderDict();
  }
});
document.getElementById("search-clear").addEventListener("click", () => {
  clearTimeout(searchTimer);
  state.search = "";
  state.page = 1;
  renderDict();
});"""
)
html = html.replace('  state.typeFilter = btn.getAttribute("data-type");\n  renderDict();', '  state.typeFilter = btn.getAttribute("data-type");\n  state.page = 1;\n  renderDict();')
html = html.replace('  state.jlptFilter = btn.getAttribute("data-jlpt");\n  renderDict();', '  state.jlptFilter = btn.getAttribute("data-jlpt");\n  state.page = 1;\n  renderDict();')
html = html.replace('    state.search = xrefBtn.getAttribute("data-xref");\n    state.typeFilter = "all";\n    state.jlptFilter = "all";\n    renderDict();', '    state.search = xrefBtn.getAttribute("data-xref");\n    state.typeFilter = "all";\n    state.jlptFilter = "all";\n    state.page = 1;\n    renderDict();')
html = html.replace('  state.search = btn.getAttribute("data-lookup");\n  state.typeFilter = "all";\n  state.jlptFilter = "all";\n  switchTab("dict");', '  state.search = btn.getAttribute("data-lookup");\n  state.typeFilter = "all";\n  state.jlptFilter = "all";\n  state.page = 1;\n  switchTab("dict");')

# 8. Update json-import
old_import_block = """      const data = JSON.parse(String(reader.result));
      if (!Array.isArray(data)) throw new Error("not array");
      let added = 0;
      data.forEach((item, idx) => {
        if (!item || !item.kanji) return;
        state.entries.push({
          id: item.id || ("imp-" + Date.now() + "-" + idx),
          type: item.type || "word",
          kanji: String(item.kanji),
          kana: String(item.kana || ""),
          common: Boolean(item.common),
          jlpt: item.jlpt || "",
          pos: item.pos || "",
          gloss: typeof item.gloss === "object" && item.gloss ? item.gloss : { "zh-TW": String(item.gloss || ""), "en": "" },
          note: String(item.note || ""),
          xref: Array.isArray(item.xref) ? item.xref : [],
          source: "imported"
        });
        added++;
      });
      saveState();
      showToast(t().toastImported(added));
      renderDict();"""

new_import_block = """      const data = JSON.parse(String(reader.result));
      let added = 0;
      const newItems = [];
      if (Array.isArray(data)) {
        data.forEach((item, idx) => {
          if (!item || !item.kanji) return;
          newItems.push({
            id: item.id || ("imp-" + Date.now() + "-" + idx),
            type: item.type || "word",
            kanji: String(item.kanji),
            kana: String(item.kana || ""),
            common: Boolean(item.common),
            jlpt: item.jlpt || "",
            pos: item.pos || "",
            pitch: item.pitch || "",
            zo: item.zo || "",
            gloss: typeof item.gloss === "object" && item.gloss ? item.gloss : { "zh-TW": String(item.gloss || ""), "en": "" },
            note: String(item.note || ""),
            xref: Array.isArray(item.xref) ? item.xref : [],
            source: "imported"
          });
          added++;
        });
      } else if (data && typeof data === "object") {
        Object.keys(data).forEach((k, idx) => {
          const val = String(data[k] == null ? "" : data[k]).trim();
          if (!k.trim() || !val) return;
          newItems.push({
            id: "imp-" + Date.now() + "-" + idx,
            type: "word",
            kanji: k.trim(),
            kana: "",
            common: false,
            jlpt: "",
            pos: "",
            pitch: "",
            zo: "",
            gloss: { "zh-TW": val, "en": "" },
            note: "",
            xref: [],
            source: "imported"
          });
          added++;
        });
      } else {
        throw new Error("unrecognized format");
      }
      if (added > 0) {
        state.customEntries = [...newItems, ...state.customEntries];
        state.entries = [...newItems, ...state.entries];
        state.page = 1;
      }
      saveState();
      showToast(t().toastImported(added));
      renderDict();"""

assert old_import_block in html
html = html.replace(old_import_block, new_import_block, 1)

# 9. Admin approve overrides
old_approve = """    if (sub.kind === "edit" && sub.targetId) {
      const target = state.entries.find(x => x.id === sub.targetId);
      if (target) {
        target.gloss[sub.locale] = sub.afterGloss;
        if (sub.jlpt) target.jlpt = sub.jlpt;
        if (sub.kana) target.kana = sub.kana;
        target.source = target.source.includes("community") ? target.source : target.source + " + community";
      }
    } else {
      state.entries.unshift({
        id: "com-" + Date.now(),
        type: sub.type || "word",
        kanji: sub.kanji,
        kana: sub.kana,
        common: false,
        jlpt: sub.jlpt || "",
        pos: sub.type,
        gloss: { [sub.locale]: sub.afterGloss },
        note: sub.note || "",
        xref: [],
        source: "community"
      });
    }"""

new_approve = """    if (sub.kind === "edit" && sub.targetId) {
      const target = state.entries.find(x => x.id === sub.targetId);
      if (target) {
        target.gloss[sub.locale] = sub.afterGloss;
        if (sub.jlpt) target.jlpt = sub.jlpt;
        if (sub.kana) target.kana = sub.kana;
        target.source = target.source.includes("community") ? target.source : target.source + " + community";
        const isCustom = state.customEntries.some(x => x.id === target.id);
        if (!isCustom) {
          const prevOv = state.entryOverrides[target.id] || { gloss: {} };
          state.entryOverrides[target.id] = {
            gloss: { ...(prevOv.gloss || {}), [sub.locale]: sub.afterGloss },
            jlpt: sub.jlpt || prevOv.jlpt || "",
            kana: sub.kana || prevOv.kana || "",
            source: target.source
          };
        }
      }
    } else {
      const newEntry = {
        id: "com-" + Date.now(),
        type: sub.type || "word",
        kanji: sub.kanji,
        kana: sub.kana,
        common: false,
        jlpt: sub.jlpt || "",
        pos: sub.type,
        pitch: "",
        zo: "",
        gloss: { [sub.locale]: sub.afterGloss },
        note: sub.note || "",
        xref: [],
        source: "community"
      };
      state.customEntries.unshift(newEntry);
      state.entries.unshift(newEntry);
      state.page = 1;
    }"""

assert old_approve in html
html = html.replace(old_approve, new_approve, 1)

OUT_HTML.write_text(html, encoding="utf-8")
print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")
