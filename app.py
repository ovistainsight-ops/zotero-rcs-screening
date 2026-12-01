import streamlit as st
from pyzotero import zotero
import pandas as pd
import altair as alt
import io

# ─── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Zotero RCS Screening Tool",
    page_icon="🔬",
    layout="centered"
)

# ─── Styles ────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #1a1a2e, #16213e);
        padding: 2rem;
        border-radius: 12px;
        color: white;
        margin-bottom: 2rem;
        text-align: center;
    }
    .main-header p { color: #cccccc; margin: 0.5rem 0 0 0; }
    .step-box {
        border: 2px solid #e0e0e0;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
        background: #fafafa;
    }
    .step-box.active  { border-color: #1a1a2e; background: #ffffff; }
    .step-box.done    { border-color: #4CAF50; background: #f9fff9; }
    .step-box.locked  { opacity: 0.4; }
    .step-title       { font-size: 1.1rem; font-weight: 700; color: #1a1a2e; margin-bottom: 0.3rem; }
    .step-subtitle    { font-size: 0.85rem; color: #888; margin-bottom: 1rem; }
    .step-number      {
        display: inline-block;
        background: #1a1a2e; color: white;
        border-radius: 50%; width: 28px; height: 28px;
        text-align: center; line-height: 28px;
        font-weight: bold; margin-right: 8px; font-size: 0.9rem;
    }
    .step-number.done-num { background: #4CAF50; }
</style>
""", unsafe_allow_html=True)

# ─── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>🔬 Zotero RCS Screening Tool</h1>
    <p>Score articles from your Zotero library against the 14 Reporting Completeness Score (RCS) elements</p>
</div>
""", unsafe_allow_html=True)

# ─── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("❓ How to use")
    st.markdown("""
Follow the **4 steps** on the main page:

1. Enter your Zotero credentials and connect
2. Choose which collection to screen
3. Review or edit the 14 RCS keywords
4. Run screening and explore results

---
**How to get your credentials:**

🔑 Go to [zotero.org/settings/security](https://zotero.org/settings/security)

- **Library ID** — shown as *"Your user ID for use in API calls is XXXXXXX"*
- **API Key** — click *"Create new private key"*, enable:
  - ✅ Allow library access
  - ✅ Allow notes access
  - ✅ Allow write access

Then click Save Key and copy it immediately.

---
🔒 Your keys are never stored — session only.
    """)

    st.divider()
    st.subheader("⚙️ Options")
    output_mode = st.radio(
        "Report detail level",
        ["Summary only", "Charts + Summary", "Full details"],
        index=1
    )
    threshold = st.slider(
        "Minimum RCS score to be eligible (%)",
        min_value=10, max_value=90, value=50, step=5
    )

# ─── Default RCS 14 elements ───────────────────────────────────────────────────
DEFAULT_RCS = """target size
target location
screen luminance
inter-stimulus interval
response window
sampling rate
calibration
head stabilization
practice trial
equipment
velocity threshold
fixation duration
artifact removal
error criteria"""

# ─── State helpers ──────────────────────────────────────────────────────────────
connected   = "zot" in st.session_state
has_coll    = "selected_collection" in st.session_state and connected
has_results = "results" in st.session_state

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 1 — Connect
# ═══════════════════════════════════════════════════════════════════════════════
s1 = "step-box done" if connected else "step-box active"
n1 = "step-number done-num" if connected else "step-number"
st.markdown(f"""
<div class="{s1}">
  <div class="step-title"><span class="{n1}">1</span>Connect to Zotero {"✅" if connected else ""}</div>
  <div class="step-subtitle">Enter your Library ID and API Key</div>
</div>
""", unsafe_allow_html=True)

if not connected:
    c1, c2 = st.columns(2)
    with c1:
        library_type = st.selectbox("Library Type", ["user", "group"])
        library_id   = st.text_input("Library ID", placeholder="e.g. 123456")
    with c2:
        api_key = st.text_input("API Key", type="password", placeholder="Paste your key here")
        st.caption("Find both at zotero.org/settings/security")

    if st.button("🔗 Connect to Zotero", type="primary", use_container_width=True):
        if not library_id or not api_key:
            st.error("Please enter both Library ID and API Key.")
        else:
            with st.spinner("Connecting..."):
                try:
                    zot = zotero.Zotero(library_id, library_type, api_key)
                    collections = zot.collections()
                    st.session_state["zot"] = zot
                    st.session_state["collections"] = {
                        c["data"]["name"]: c["key"] for c in collections
                    }
                    st.success(f"✅ Connected! Found {len(collections)} collections.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Connection failed: {e}")
else:
    st.success("✅ Connected to Zotero")

st.divider()

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 2 — Choose Collection
# ═══════════════════════════════════════════════════════════════════════════════
s2 = "step-box done" if has_coll else ("step-box active" if connected else "step-box locked")
n2 = "step-number done-num" if has_coll else "step-number"
st.markdown(f"""
<div class="{s2}">
  <div class="step-title"><span class="{n2}">2</span>Choose Collection {"✅" if has_coll else ""}</div>
  <div class="step-subtitle">Select which Zotero collection to screen</div>
</div>
""", unsafe_allow_html=True)

if connected:
    selected = st.selectbox(
        "Select collection",
        options=list(st.session_state["collections"].keys()),
        label_visibility="collapsed"
    )
    st.session_state["selected_collection"] = selected
    st.caption(f"📁 **{selected}** selected")
else:
    st.info("Complete Step 1 first.")

st.divider()

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 3 — Configure Keywords + Search Scope
# ═══════════════════════════════════════════════════════════════════════════════
s3 = "step-box active" if has_coll else "step-box locked"
st.markdown(f"""
<div class="{s3}">
  <div class="step-title"><span class="step-number">3</span>Configure Keywords & Search Scope</div>
  <div class="step-subtitle">Choose what to search and which RCS elements to look for</div>
</div>
""", unsafe_allow_html=True)

if has_coll:
    # ── Search scope selector ──────────────────────────────────────────────────
    st.markdown("**📂 What should be searched?**")
    search_scope = st.radio(
        "Search scope",
        [
            "📄 Title + Abstract only  (fast, works for all articles)",
            "📝 Title + Abstract + Notes  (includes Zotero notes)",
            "📑 Title + Abstract + Notes + PDF Full Text  (slowest, most complete)"
        ],
        label_visibility="collapsed"
    )
    st.session_state["search_scope"] = search_scope

    if "PDF" in search_scope:
        st.warning("⚠️ PDF mode only reads articles that have a PDF attached and synced to Zotero cloud. Articles without PDF will use Title + Abstract only.")

    st.divider()

    # ── Keywords ──────────────────────────────────────────────────────────────
    k1, k2 = st.columns(2)
    with k1:
        st.caption("**✅ RCS Elements — one per line**")
        keywords_raw = st.text_area(
            "RCS elements",
            value=DEFAULT_RCS,
            height=280,
            label_visibility="collapsed"
        )
    with k2:
        st.caption("**🚫 Exclusion Terms — one per line**")
        exclusion_raw = st.text_area(
            "Exclusion terms",
            value="",
            height=280,
            placeholder="e.g. animal\npediatric\ncase report\n\nLeave blank if not needed.",
            label_visibility="collapsed"
        )
else:
    st.info("Complete Steps 1 and 2 first.")

st.divider()

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 4 — Run
# ═══════════════════════════════════════════════════════════════════════════════
s4 = "step-box active" if has_coll else "step-box locked"
st.markdown(f"""
<div class="{s4}">
  <div class="step-title"><span class="step-number">4</span>Run Screening & View Results</div>
  <div class="step-subtitle">Articles scoring ≥ {threshold}% will be marked eligible</div>
</div>
""", unsafe_allow_html=True)

if has_coll:
    if st.button("▶ Start Screening", type="primary", use_container_width=True):
        keywords   = [k.strip().lower() for k in keywords_raw.splitlines() if k.strip()]
        exclusions = [k.strip().lower() for k in exclusion_raw.splitlines() if k.strip()]

        if not keywords:
            st.error("Please enter at least one RCS element.")
            st.stop()

        scope          = st.session_state.get("search_scope", "")
        use_notes      = "Notes" in scope
        use_pdf        = "PDF" in scope
        zot            = st.session_state["zot"]
        collection_key = st.session_state["collections"][selected]

        with st.spinner("Fetching articles from Zotero..."):
            try:
                all_items = zot.everything(zot.collection_items(collection_key))
            except Exception as e:
                st.error(f"Failed to fetch articles: {e}")
                st.stop()

        article_types = {"journalArticle", "conferencePaper", "preprint", "report"}
        items = [i for i in all_items
                 if i.get("data", {}).get("itemType") in article_types]

        if not items:
            st.warning("No articles found in this collection.")
            st.stop()

        results  = []
        progress = st.progress(0)
        status   = st.empty()

        for i, item in enumerate(items):
            data     = item.get("data", {})
            title    = data.get("title", "Untitled")
            abstract = data.get("abstractNote", "")
            year     = str(data.get("date", ""))[:4]
            item_key = item["key"]

            # base text
            text = (title + " " + abstract).lower()
            sources_used = ["title", "abstract"]

            # ── Notes ──────────────────────────────────────────────────────────
            if use_notes:
                try:
                    children = zot.children(item_key)
                    for child in children:
                        if child.get("data", {}).get("itemType") == "note":
                            note_text = child["data"].get("note", "")
                            text += " " + note_text.lower()
                            sources_used.append("note")
                except Exception:
                    pass

            # ── PDF ────────────────────────────────────────────────────────────
            pdf_read = False
            if use_pdf:
                try:
                    children = zot.children(item_key) if not use_notes else children
                    for child in children:
                        cdata = child.get("data", {})
                        if (cdata.get("itemType") == "attachment"
                                and cdata.get("contentType") == "application/pdf"):
                            att_key = child["key"]
                            pdf_bytes = zot.file(att_key)
                            try:
                                import PyPDF2
                                reader = PyPDF2.PdfReader(io.BytesIO(pdf_bytes))
                                pdf_text = ""
                                for page in reader.pages:
                                    pdf_text += page.extract_text() or ""
                                text += " " + pdf_text.lower()
                                sources_used.append("pdf")
                                pdf_read = True
                            except Exception:
                                pass
                            break
                except Exception:
                    pass

            # ── Score ──────────────────────────────────────────────────────────
            found    = [k for k in keywords   if k in text]
            excluded = [k for k in exclusions if k in text]
            missing  = [k for k in keywords   if k not in text]
            score    = round(len(found) / len(keywords) * 100, 1)
            eligible = score >= threshold and len(excluded) == 0

            results.append({
                "key":          item_key,
                "title":        title,
                "year":         year,
                "score":        score,
                "eligible":     eligible,
                "found":        found,
                "missing":      missing,
                "excluded":     excluded,
                "sources_used": ", ".join(set(sources_used)),
                "pdf_read":     pdf_read,
            })

            progress.progress((i + 1) / len(items))
            status.caption(f"Screening {i+1}/{len(items)}: {title[:70]}...")

        progress.empty()
        status.empty()

        st.session_state["results"]  = results
        st.session_state["keywords"] = keywords
        st.success("✅ Screening complete!")
        st.rerun()

else:
    st.info("Complete Steps 1 and 2 first.")

# ═══════════════════════════════════════════════════════════════════════════════
# RESULTS
# ═══════════════════════════════════════════════════════════════════════════════
if has_results:
    results  = st.session_state["results"]
    keywords = st.session_state.get("keywords", [])

    eligible_list   = [r for r in results if r["eligible"]]
    ineligible_list = [r for r in results if not r["eligible"]]
    pct = round(len(eligible_list) / len(results) * 100, 1) if results else 0

    pdf_count = sum(1 for r in results if r.get("pdf_read"))

    st.divider()
    st.subheader("📊 Results")

    if pdf_count:
        st.caption(f"📑 PDFs successfully read: {pdf_count} / {len(results)}")

    # Metrics
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Screened",   len(results))
    m2.metric("Eligible",         len(eligible_list))
    m3.metric("Not Eligible",     len(ineligible_list))
    m4.metric("Eligibility Rate", f"{pct}%")

    # Charts
    if output_mode in ["Charts + Summary", "Full details"]:
        c1, c2 = st.columns(2)

        with c1:
            pie_df = pd.DataFrame({
                "Status": ["Eligible", "Not Eligible"],
                "Count":  [len(eligible_list), len(ineligible_list)]
            })
            pie = alt.Chart(pie_df).mark_arc(innerRadius=55).encode(
                theta="Count:Q",
                color=alt.Color("Status:N", scale=alt.Scale(
                    domain=["Eligible", "Not Eligible"],
                    range=["#4CAF50", "#f44336"]
                )),
                tooltip=["Status", "Count"]
            ).properties(title="Eligibility Distribution", height=260)
            st.altair_chart(pie, use_container_width=True)

        with c2:
            score_df = pd.DataFrame({"RCS Score (%)": [r["score"] for r in results]})
            hist = alt.Chart(score_df).mark_bar(color="#1a1a2e", opacity=0.8).encode(
                x=alt.X("RCS Score (%):Q", bin=alt.Bin(maxbins=20)),
                y=alt.Y("count()", title="Number of Articles"),
                tooltip=["count()"]
            ).properties(title="RCS Score Distribution", height=260)
            st.altair_chart(hist, use_container_width=True)

        kw_counts = {k: sum(1 for r in results if k in r["found"]) for k in keywords}
        kw_df = pd.DataFrame({
            "Element": list(kw_counts.keys()),
            "Articles reporting (%)": [
                round(v / len(results) * 100, 1) for v in kw_counts.values()
            ]
        }).sort_values("Articles reporting (%)")

        bar = alt.Chart(kw_df).mark_bar(color="#16213e").encode(
            x=alt.X("Articles reporting (%):Q", scale=alt.Scale(domain=[0, 100])),
            y=alt.Y("Element:N", sort=None),
            tooltip=["Element", "Articles reporting (%)"]
        ).properties(title="RCS Element Coverage Across All Articles", height=320)
        st.altair_chart(bar, use_container_width=True)

    # Eligible
    st.markdown("### ✅ Eligible Articles")
    if eligible_list:
        for r in sorted(eligible_list, key=lambda x: -x["score"]):
            with st.expander(f"🟢 **{r['score']}%** — {r['title'][:90]} ({r['year']})"):
                st.caption(f"Sources searched: {r['sources_used']}")
                st.markdown("**Elements found:** " + " ".join([f"`{k}`" for k in r["found"]]))
                if r["missing"]:
                    st.markdown("**Missing:** " + " ".join([f"`{k}`" for k in r["missing"]]))
    else:
        st.info("No eligible articles found. Try lowering the threshold in the sidebar.")

    # Not eligible
    if output_mode == "Full details":
        st.markdown("### ❌ Not Eligible Articles")
        for r in sorted(ineligible_list, key=lambda x: -x["score"]):
            with st.expander(f"🔴 **{r['score']}%** — {r['title'][:90]} ({r['year']})"):
                st.caption(f"Sources searched: {r['sources_used']}")
                st.markdown("**Found:** " + (" ".join([f"`{k}`" for k in r["found"]]) or "none"))
                st.markdown("**Missing:** " + " ".join([f"`{k}`" for k in r["missing"]]))
                if r["excluded"]:
                    st.markdown("**Excluded by:** " + " ".join([f"`{k}`" for k in r["excluded"]]))

    # Save to Zotero
    st.divider()
    st.subheader("💾 Save Results to Zotero")
    st.caption("Adds RCS score tags to each article in your Zotero library.")

    t1, t2 = st.columns(2)
    with t1:
        tag_yes = st.text_input("Tag — eligible",     value="RCS_ELIGIBLE")
    with t2:
        tag_no  = st.text_input("Tag — not eligible", value="RCS_NOT_ELIGIBLE")

    if st.button("💾 Save Tags to Zotero", type="primary"):
        zot    = st.session_state["zot"]
        saved  = 0
        errors = 0
        prog   = st.progress(0)

        for i, r in enumerate(results):
            try:
                item = zot.item(r["key"])
                tags = [t for t in item["data"].get("tags", [])
                        if not t["tag"].startswith("RCS_")]
                tags.append({"tag": tag_yes if r["eligible"] else tag_no})
                tags.append({"tag": f"RCS_{r['score']}pct"})
                item["data"]["tags"] = tags
                zot.update_item(item)
                saved += 1
            except Exception:
                errors += 1
            prog.progress((i + 1) / len(results))

        prog.empty()
        if saved:
            st.success(f"✅ Saved tags for {saved} articles in Zotero!")
        if errors:
            st.warning(f"⚠️ Could not update {errors} articles.")

    # Export
    st.divider()
    df_export = pd.DataFrame([{
        "Title":            r["title"],
        "Year":             r["year"],
        "RCS Score (%)":    r["score"],
        "Eligible":         "Yes" if r["eligible"] else "No",
        "Sources Searched": r["sources_used"],
        "PDF Read":         "Yes" if r.get("pdf_read") else "No",
        "Elements Found":   ", ".join(r["found"]),
        "Elements Missing": ", ".join(r["missing"]),
    } for r in results])

    st.download_button(
        "⬇️ Download Results as CSV",
        data=df_export.to_csv(index=False).encode("utf-8"),
        file_name="rcs_screening_results.csv",
        mime="text/csv",
        use_container_width=True
    )
    
