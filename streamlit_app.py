import html
import re
import urllib.parse
import urllib.request
from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(page_title="ReLoop — Rethinking Waste", page_icon="♻️", layout="centered")

RULES = [
    (["light bulb", "lightbulb", "led bulb", "cfl", "fluorescent", "bulb"], "Hazardous / Special E-Waste", "SPECIAL E-WASTE (Never Put in Glass Bin!)", "Bulbs use special glass and electronics (and CFLs contain mercury) that ruin glass recycling furnaces.", ["Unplug fixture & let bulb cool", "Wrap fragile glass in newspaper", "Drop at a hardware store or supermarket bulb recycling box"], "error", 0.08, 0.30),
    (["car battery", "powerbank", "vape", "lithium", "batteries", "battery", "aa", "aaa"], "Hazardous / Special E-Waste", "HAZARDOUS E-WASTE (Fire Risk — Do Not Bin!)", "Batteries and vapes spark fires in garbage trucks and leak toxic metals into soil.", ["Tape over exposed battery terminals", "Store in a dry, non-metal container", "Take to a supermarket battery drop-off bin or e-waste center"], "error", 0.10, 0.50),
    (["paint", "varnish", "solvent", "motor oil", "pesticide", "aerosol"], "Hazardous / Special E-Waste", "HAZARDOUS WASTE (Never Pour Down Drain!)", "Liquid paint and chemicals contaminate waterways and soil.", ["Seal the lid tightly so it cannot leak", "Keep in its original labeled container", "Drop at a municipal hazardous waste depot (empty aerosols go in metal recycling)"], "error", 2.00, 5.00),
    (["medicine", "medication", "pills", "syringe", "inhaler"], "Hazardous / Special E-Waste", "PHARMACY TAKE-BACK (Never Flush!)", "Flushing expired medicines pollutes rivers and harms aquatic life.", ["Remove personal labels from boxes", "Keep pills in original blister packs", "Return to any local pharmacy medicine take-back bin"], "error", 0.15, 0.40),
    (["coffee cup", "takeaway cup", "paper cup"], "Prevent Contamination", "NOT PAPER RECYCLABLE (Plastic-Lined!)", "Takeaway paper cups have a hidden waterproof plastic lining that ruins paper recycling pulp.", ["Pour out any leftover drink completely", "Slide off the cardboard sleeve and recycle the sleeve", "Place the plastic-lined cup in general waste (or use a specialized cup bin)"], "error", 0.02, 0.08),
    (["pizza box", "greasy cardboard", "takeout box"], "Recyclable / Compostable", "PARTIALLY RECYCLABLE (Split It!)", "Grease and melted cheese ruin clean cardboard recycling batches.", ["Tear off the clean, oil-free top lid", "Flatten and place the clean lid in paper/cardboard recycling", "Compost or bin the greasy bottom half"], "success", 0.40, 0.90),
    (["juice box", "milk carton", "tetra pak", "carton"], "Recyclable / Compostable", "CARTON RECYCLING (Rinse & Flatten)", "Drink cartons are made of layered paperboard, plastic, and aluminum.", ["Empty all liquid & give a quick rinse", "Push the plastic straw back inside the carton", "Flatten completely and place in carton/mixed recycling"], "success", 0.04, 0.12),
    (["plastic bottle", "water bottle", "soda bottle", "cooldrink bottle", "milk bottle"], "Recyclable / Compostable", "RECYCLABLE PLASTIC (Keep Cap On)", "Clear PET (#1) and HDPE (#2) bottles are high-demand recyclables when clean.", ["Empty all liquid & rinse lightly", "Crush the bottle flat to save space", "Screw the plastic cap back on so sorting machines catch it"], "success", 0.05, 0.15),
    (["plastic bag", "grocery bag", "shopping bag", "bread bag", "cling wrap", "bubble wrap"], "Prevent Contamination", "SOFT PLASTIC RECYCLING (Store Drop-Off Only)", "Stretchy plastic bags tangle and jam automated curbside sorting rollers.", ["Shake out crumbs and make sure plastic is dry", "Bundle clean soft plastics together inside one bag", "Drop into a supermarket soft-plastic recycling bin"], "warning", 0.02, 0.06),
    (["chip packet", "crisp packet", "sweet wrapper", "candy wrapper", "foil packet"], "Prevent Contamination", "NON-RECYCLABLE FOIL WRAPPER", "Multi-layer metallized snack wrappers cannot be separated by standard recycling plants.", ["Keep strictly out of paper and plastic recycling bins", "Pack clean, dry wrappers into an eco-brick if used locally", "Otherwise dispose in general waste"], "error", 0.02, 0.05),
    (["plastic straw", "plastic fork", "plastic spoon", "plastic cutlery", "styrofoam", "straw"], "Prevent Contamination", "NON-RECYCLABLE (Too Small / Polystyrene)", "Small utensils fall through sorting screens and styrofoam breaks into microplastics.", ["Wash sturdy plastic cutlery for reuse in packed lunches", "Keep styrofoam trays out of recycling bins", "Dispose broken pieces in general waste"], "error", 0.02, 0.06),
    (["soda can", "cooldrink can", "tuna tin", "beans tin", "aluminum", "foil", "can", "tin"], "Recyclable / Compostable", "HIGH-VALUE METAL RECYCLABLE", "Recycling aluminum saves 95% of the energy needed to make new metal from raw ore.", ["Rinse out leftover food or drink residue", "Scrunch clean aluminum foil into a golf-ball size", "Place straight into metal or mixed recycling"], "success", 0.05, 0.60),
    (["jam jar", "sauce bottle", "wine bottle", "glass jar", "jar", "glass"], "Recyclable / Compostable", "HIGH-VALUE GLASS RECYCLABLE", "Glass can be melted and recycled endlessly without losing purity or quality.", ["Rinse out food residue thoroughly", "Remove metal lid (recycle the lid separately)", "Place glass jar in a glass bottle bank or recycling bin"], "success", 0.30, 0.25),
    (["tea bag", "coffee grounds", "banana peel", "apple core", "egg shell", "food scraps", "leaves"], "Recyclable / Compostable", "COMPOSTABLE ORGANICS (Keep Out of Landfill!)", "Organic scraps create methane gas when trapped in landfills without oxygen.", ["Tear open synthetic tea bags if they aren't paper", "Add scraps to a home compost bin, bokashi bucket, or garden heap", "Use the finished compost to enrich soil"], "success", 0.20, 0.45),
    (["wet wipe", "baby wipe", "makeup wipe", "paper towel", "tissue", "napkin"], "Prevent Contamination", "NOT RECYCLABLE (Compost Clean Paper Only)", "Wet wipes contain plastic fibers that clog pipes, and tissues have fibers too short to pulp.", ["Never flush wet wipes down the toilet", "Add clean, unbleached paper napkins to compost", "Place used wet wipes in general waste"], "error", 0.02, 0.05),
    (["toothbrush", "toothpaste tube", "razor", "makeup", "mascara"], "Repair / Upcycle / Donate", "MIXED MATERIALS (Upcycle or Specialty Drop-Off)", "Mixed plastic-and-rubber brushes and razors cannot be sorted by curbside machines.", ["Sanitize old toothbrush in boiling water to scrub shoes/keyboards", "Squeeze toothpaste tubes completely flat", "Check local specialty beauty/oral-care drop-off bins"], "warning", 0.03, 0.08),
    (["shampoo bottle", "soap bottle", "detergent bottle", "spray bottle", "bleach bottle"], "Recyclable / Compostable", "RECYCLABLE HDPE PLASTIC (Remove Pump)", "Thick HDPE (#2) bottles recycle easily once metal pump springs are removed.", ["Rinse out remaining soap suds", "Unscrew the spring-loaded pump nozzle (trash pump)", "Flatten the bottle and place in plastic recycling"], "success", 0.10, 0.25),
    (["toilet roll", "cardboard tube", "cereal box", "egg carton", "amazon box", "cardboard"], "Recyclable / Compostable", "RECYCLABLE / COMPOSTABLE CARDBOARD", "Clean, dry cardboard is one of the highest-demand recycling materials.", ["Peel off plastic packing tape and shipping labels", "Flatten boxes completely to save bin space", "Place in paper/cardboard recycling or shred for compost"], "success", 0.15, 0.40),
    (["till slip", "thermal paper", "receipt"], "Prevent Contamination", "NOT RECYCLABLE (BPA/BPS Coated Paper)", "Shiny thermal store receipts are coated with chemicals that contaminate recycled paper pulp.", ["Keep strictly out of paper recycling bins", "Switch to digital/email receipts where possible", "Dispose in general waste"], "error", 0.01, 0.02),
    (["frying pan", "saucepan", "cookware", "baking tray", "pot", "knife"], "Repair / Upcycle / Donate", "SCRAP METAL RECYCLING / DONATE", "Cookware is made of heavy steel, cast iron, or aluminum—not packaging tin.", ["Donate usable pots and pans to local charity shops", "Remove loose plastic/wooden handles if possible", "Take damaged metal pans to a scrap metal recycler"], "info", 1.20, 4.50),
    (["ceramic", "porcelain", "mirror", "plate", "mug", "bowl", "flower pot"], "Prevent Contamination", "NOT GLASS RECYCLABLE (Different Melting Point!)", "Ceramics, mugs, and mirrors have a higher melting point than bottle glass and ruin furnaces.", ["Donate intact dishes to charity or second-hand shops", "Repurpose chipped mugs as plant pots or desk holders", "Wrap broken shards safely in paper for general waste"], "error", 0.40, 0.50),
    (["furniture", "chair", "table", "desk", "bookshelf", "couch", "sofa", "wooden pallet"], "Repair / Upcycle / Donate", "REPAIR / DONATE / UPCYCLE WOOD", "Most wobbly wooden furniture only needs wood glue, screws, or light sanding.", ["Tighten loose joints with wood glue and clamps", "Donate usable furniture to community shelters", "Salvage clean, untreated wood for DIY projects"], "info", 12.0, 28.0),
    (["mattress", "pillow", "duvet", "blanket", "curtain"], "Repair / Upcycle / Donate", "BULKY RECYCLING / SHELTER DONATION", "Mattresses clog landfills for decades, yet their steel springs and foam can be recycled.", ["Donate clean old blankets and towels to animal shelters", "Contact a local bulky-waste mattress recycler to strip springs", "Cut worn cotton sheets into reusable cleaning cloths"], "info", 15.0, 35.0),
    (["toy", "lego", "board game", "puzzle", "doll"], "Repair / Upcycle / Donate", "DONATE / REUSE (Mixed ABS Plastics)", "Toys are made of mixed plastics that standard recycling machines cannot separate.", ["Remove any batteries inside first (recycle batteries separately)", "Wipe clean and bag all matching pieces together", "Donate to schools, creches, or children's charities"], "info", 0.50, 1.80),
]
def smart_recycle_fallback(raw_item):
    item = raw_item.strip().lower()
    safe_name = html.escape(raw_item.strip().title())

    if any(w in item for w in ["plastic", "pvc", "vinyl", "nylon", "acrylic"]):
        s1 = "Rinse off any food, dirt, or liquid residue completely"
        s2 = "Check the bottom triangle: #1 (PET), #2 (HDPE), and #5 (PP) go in curbside recycling"
        s3 = "If unnumbered or mixed plastic, check the Earth911 recycling guide below"
        return "Recyclable / Compostable", f"PLASTIC RECYCLING ({safe_name})", f"'{safe_name}' is plastic—check the resin triangle (#1 to #7).", [s1, s2, s3], "info", 0.15, 0.35

    if any(w in item for w in ["metal", "steel", "iron", "copper", "brass", "wire"]):
        s1 = "Remove any non-metal attachments (like plastic or wood handles)"
        s2 = "Small clean tins go straight into curbside metal recycling"
        s3 = "Larger metal items go to a local scrap metal yard or municipal drop-off"
        return "Recyclable / Compostable", f"METAL RECYCLING ({safe_name})", f"'{safe_name}' is metal—it can be melted down and recycled infinitely.", [s1, s2, s3], "success", 0.80, 2.50

    if any(w in item for w in ["wood", "wooden", "bamboo", "timber", "cork"]):
        s1 = "Remove nails, screws, or metal hinges first"
        s2 = "Untreated wood or bamboo can be chipped for garden mulch or compost"
        s3 = "Painted or varnished wood should be donated or taken to a timber depot"
        return "Recyclable / Compostable", f"WOOD RECYCLING ({safe_name})", f"Untreated '{safe_name}' can be reused, mulched, or composted.", [s1, s2, s3], "info", 1.50, 3.00

    if any(w in item for w in ["cotton", "wool", "leather", "denim", "fabric", "cloth"]):
        s1 = "Wash and dry the item cleanly before donating or recycling"
        s2 = "Donate usable items to local charity shops or shelters"
        s3 = "Place worn-out fabric in a textile bank or cut into cleaning rags"
        return "Repair / Upcycle / Donate", f"TEXTILE RECYCLING ({safe_name})", f"'{safe_name}' is a textile that can be mended, donated, or fiber-recycled.", [s1, s2, s3], "info", 0.40, 2.00

    s1 = f"Separate '{safe_name}' by material (paper, clean plastic, metal, or electronics)"
    s2 = "Rinse off any food or liquid residue so it does not contaminate other bins"
    s3 = "Use the iFixit, Instructables & Earth911 links below to repair, upcycle, or recycle"
    return "Repair / Upcycle / Donate", f"HOW TO RECYCLE: {safe_name.upper()}", f"Follow these 3 universal steps to recycle or upcycle '{safe_name}':", [s1, s2, s3], "info", 0.25, 0.50
def classify_item(raw_item):
    item = raw_item.strip().lower()
    for kws, bucket, st_label, tip, steps, btype, wk, ck in RULES:
        if any(k in item for k in kws):
            return bucket, st_label, tip, steps, btype, wk, ck
    return smart_recycle_fallback(raw_item)


@st.cache_data(ttl=3600, show_spinner=False)
def get_guides_safe(item):
    results = []
    seen = set()
    q = urllib.parse.quote(item)
    q_rec = urllib.parse.quote("recycle " + item)

    sources = [
        (f"https://ifixit.com{q}", r'href="(/Guide/[^"]+)"[^>]*>([^<]{10,})<', "Repair Guide", "https://ifixit.com"),
        (f"https://instructables.com{q_rec}/", r'href="(/id/[^"]+)"[^>]*>([^<]{10,})<', "DIY Upcycle", "https://instructables.com")
    ]

    for base, pat, tag, domain in sources:
        try:
            req = urllib.request.Request(base, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=3) as resp:
                raw_html = resp.read().decode("utf-8", errors="ignore")
            for href, title in re.findall(pat, raw_html):
                url = domain + href
                if url not in seen:
                    seen.add(url)
                    results.append((tag, html.unescape(title.strip()), url))
                if len(results) >= 4:
                    break
        except Exception:
            pass

    if not results:
        results.append(("iFixit Repair Search", f"Step-by-step repair manuals for '{item}'", f"https://ifixit.com{q}"))
        results.append(("Instructables DIY", f"Creative upcycling projects for '{item}'", f"https://instructables.com{q_rec}/"))

    results.append(("Earth911 Recycling Guide", f"Exact recycling rules for '{item}'", f"https://earth911.com{q}"))
    return results
if "history" not in st.session_state:
    st.session_state.history = []
if "quick_item" not in st.session_state:
    st.session_state.quick_item = ""

st.title("♻️ ReLoop — Rethinking Waste")
st.caption("Type any item to learn exact step-by-step recycling instructions, prevent contamination, and track CO₂ saved.")

tab1, tab2 = st.tabs(["🔍 How to Recycle an Item", "🗑️ Whole-Bin Batch Audit"])

with tab1:
    st.write("**Quick-Test Examples (Click to try):**")
    qcols = st.columns(4)
    if qcols[0].button("💡 Lightbulb"):
        st.session_state.quick_item = "lightbulb"
    if qcols[1].button("☕ Coffee Cup"):
        st.session_state.quick_item = "coffee cup"
    if qcols[2].button("🍕 Pizza Box"):
        st.session_state.quick_item = "greasy pizza box"
    if qcols[3].button("🔌 Toaster"):
        st.session_state.quick_item = "broken toaster"

    with st.form("check_form"):
        item_input = st.text_input("Type ANY item you want to recycle or dispose of:", value=st.session_state.quick_item, placeholder="e.g., ceramic mug, metal spoon, wooden chair, batteries, umbrella...")
        submitted = st.form_submit_button("Show How to Recycle This Item", type="primary")

    active_item = item_input.strip() if submitted else st.session_state.quick_item
    if active_item:
        st.session_state.quick_item = ""
        bucket, st_label, tip, steps, box_type, w_kg, c_kg = classify_item(active_item)

        st.session_state.history.insert(0, {
            "Time": datetime.now().strftime("%H:%M:%S"),
            "Item": active_item.title(),
            "Action Stream": bucket,
            "Decision": st_label,
            "Waste Saved (kg)": w_kg,
            "CO2 Saved (kg)": c_kg
        })

        getattr(st, box_type)(f"### {active_item.title()} → {st_label}\n**Why:** {tip}\n\n**Estimated Impact:** Diverts ~**{w_kg} kg** waste & saves ~**{c_kg} kg CO₂e**")

        st.subheader(f"♻️ Step-by-Step: How to Recycle '{active_item.title()}'")
        for idx, s in enumerate(steps, 1):
            st.markdown(f"**Step {idx}:** {s}")

        st.subheader("🔧 Live Repair, Upcycle & Recycling Guides")
        for tag, title, url in get_guides_safe(active_item.lower()):
            st.markdown(f"- **[{tag}]** [{title}]({url})")

with tab2:
    st.write("Audit an entire household bin or classroom trash bag at once (separate items with commas or new lines):")
    with st.form("batch_form"):
        batch_text = st.text_area("Paste multiple items:", value="coffee cup, lightbulb, greasy pizza box, soda can, broken headphones", height=100)
        batch_submit = st.form_submit_button("Run Full Bin Audit", type="primary")

    if batch_submit and batch_text.strip():
        raw_items = [x.strip() for x in re.split(r"[,\n]+", batch_text) if x.strip()]
        batch_rows = []
        for it in raw_items:
            bucket, st_label, tip, steps, _, w_kg, c_kg = classify_item(it)
            entry = {
                "Time": datetime.now().strftime("%H:%M:%S"),
                "Item": it.title(),
                "Action Stream": bucket,
                "How to Recycle": " -> ".join(steps),
                "Waste Saved (kg)": w_kg,
                "CO2 Saved (kg)": c_kg
            }
            st.session_state.history.insert(0, {
                "Time": entry["Time"],
                "Item": entry["Item"],
                "Action Stream": bucket,
                "Decision": st_label,
                "Waste Saved (kg)": w_kg,
                "CO2 Saved (kg)": c_kg
            })
            batch_rows.append(entry)
        st.success(f"Audited {len(batch_rows)} items! Here is how to recycle every item in your bin:")
        st.dataframe(pd.DataFrame(batch_rows)[["Item", "Action Stream", "How to Recycle", "Waste Saved (kg)", "CO2 Saved (kg)"]], hide_index=True)

st.divider()
st.subheader("📈 Measurable Waste Diversion Dashboard")

total_items = len(st.session_state.history)
total_kg = round(sum(r["Waste Saved (kg)"] for r in st.session_state.history), 2)
total_co2 = round(sum(r["CO2 Saved (kg)"] for r in st.session_state.history), 2)

col1, col2, col3 = st.columns(3)
col1.metric("Items Audited", total_items)
col2.metric("Landfill Diverted", f"{total_kg} kg")
col3.metric("CO₂ Prevented", f"{total_co2} kg")

if st.session_state.history:
    df = pd.DataFrame(st.session_state.history)
    stream_counts = df["Action Stream"].value_counts()
    st.bar_chart(stream_counts)

    with st.expander("📋 View Full Audit Log & Export CSV Dataset", expanded=True):
        st.dataframe(df, hide_index=True)
        csv_data = df.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Download Audit Dataset (waste_log.csv)", data=csv_data, file_name="waste_log.csv", mime="text/csv")
