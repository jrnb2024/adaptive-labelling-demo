# Glassons Brand DNA Brief

**Version**: 1.0
**Last Updated**: 2026-01-24
**Data Sources**:
- Primary: Glassons website (glassons.com/nz) - live research (NZ VPN)
- Primary: Product descriptions from production feed (14,661 products)
- Primary: Automated Brand DNA analysis (brand_dna_analyzer.py)

---

## 1. Brand Profile

### 1.1 Basic Information
| Field | Value |
|-------|-------|
| **Brand Name** | Glassons |
| **Parent Company** | Hallenstein Glasson Holdings Limited |
| **Sister Brand** | Hallenstein Brothers (menswear) |
| **Primary Market** | NZ, AU |
| **Primary Department** | Womenswear |

### 1.2 Target Customer Profile (from website analysis)
| Dimension | Description |
|-----------|-------------|
| **Age Range** | 18-30 (young, trend-conscious women) |
| **Body Focus** | Standard sizing (NZ 6-16), no Petite range, Plus available |
| **Style Persona** | "Trendy", "Going Out", "Casual" - young fashion-forward |
| **Price Position** | Budget to Mid-market (NZD $15-80 for most items) |
| **Lifestyle** | Young, social, trend-driven - selfie culture |
| **Key Occasions** | "Casual", "Going Out", "Work", "Active" |

### 1.3 Brand Voice & Values (from website copy)
- **Tagline/Campaign**: Youth-focused fast fashion
- **Marketing Language**:
  - "effortless", "day to night transition"
  - "perfect for pairing with..."
  - Product badges: "SELLING FAST", "NEW IN", "ONLINE EXCLUSIVE"
- **Key Features Promoted**:
  - Afterpay available (buy now, pay later)
  - "GET SOME STYLING INSPIRATION" - outfit suggestions
  - "STYLE IT WITH" - cross-selling
- **Avoided Associations**: Professional/corporate, classic, mature

---

## 2. Semantic Mappings (from Primary Sources)

### 2.1 Fit Semantics (from production data)

Glassons uses straightforward fit terminology:

| Brand Term | Distribution | Context |
|------------|-------------|---------|
| `Tight` | 40.5% | Most common - bodycon, fitted styles |
| `Body Skimming` | 14.0% | Close but not restrictive |
| `Straight Cut` | 9.7% | Clean lines, minimal shaping |
| `Loose` | 8.2% | Relaxed, oversized |
| `Tailored/Fitted` | 5.7% | Structured pieces |
| `Wide Leg` | 5.2% | Bottoms - wide silhouette |

**Key Insight**: Glassons heavily favors "Tight" fit (40.5% of products) - reflecting young, body-conscious demographic.

### 2.2 Sleeve Style Semantics (from production data)

**Sleeve Style Distribution:**
| Label | Count | % | Notes |
|-------|-------|---|-------|
| Standard | 2,595 | 33.3% | Basic set-in sleeves |
| Sleeveless | 1,529 | 19.6% | No sleeves |
| Spaghetti Straps | 1,120 | 14.4% | Thin straps - high for summer brand |
| Vest Strap | 752 | 9.6% | Wider straps than spaghetti |
| Strapless | 612 | 7.8% | No straps |
| Capped | 399 | 5.1% | Short cap sleeves |
| Asymmetric | 357 | 4.6% | One-shoulder styles |
| Balloon | 99 | 1.3% | Volume sleeves |
| Puffed | 88 | 1.1% | Puff sleeves |

**Key observations:**
1. **High sleeveless percentage** (55.8% by sleeve length) - summer/going-out focus
2. **Strap variations common** - Spaghetti Straps (14.4%) + Vest Strap (9.6%) + Strapless (7.8%)
3. **Balloon vs Puffed** - similar rarity, need title-driven classification

### 2.3 Title Keyword Analysis (from production data)

| Keyword | Count | Notes |
|---------|-------|-------|
| `long sleeve` | 572 | Very common in titles |
| `short sleeve` | 174 | Common in titles |
| `cap` | 112 | "Cap sleeve" terminology |
| `puff` | 105 | "Puff sleeve" in titles |
| `maxi` | 596 | Length indicator in title |
| `tailored` | 542 | Style/fit indicator |
| `midi` | 119 | Length indicator |
| `relaxed` | 223 | Fit indicator |
| `fitted` | 160 | Fit indicator |

**Implication**: Like Ann Taylor, Glassons embeds attributes in product titles - name-driven labeling applies.

### 2.4 Waist Semantics (from production data)

| Term | Distribution | Context |
|------|-------------|---------|
| `Mid/Regular Rise` | 50.8% | Default waist height |
| `High Rise` | 27.9% | Higher waist |
| `Low Rise` | 21.3% | **Notably high** - trend returning |

**Key Insight**: Glassons has significant Low Rise products (21.3%) - much higher than Ann Taylor - reflecting trend-forward approach and 2024-2026 low-rise resurgence.

### 2.5 Description Pattern (from website observation)

Glassons descriptions are **brief and marketing-focused**, not construction-detailed:

**Example 1** (Dress):
> "This linen blend maxi dress features puff sleeves and an elegant open tie-back design. Perfect for effortless summer styling."

**Example 2** (Top):
> "This blouse features delicate frill detailing and soft cap sleeves that adds subtle volume. Perfect for pairing with denim, tailored pants, or skirts for an easy day to night transition."

**Pattern**: `[Marketing intro]. [Feature highlights]. [Styling suggestion].`

**No structured fields** like Ann Taylor's `Fit:`, `Length:`, `Hit:` etc.

---

## 3. Category Structure (from website navigation)

### 3.1 Primary Navigation
- NEW ARRIVALS
- BEST SELLERS
- CLOTHING
- TOPS
- BOTTOMS
- DRESSES
- SWIMWEAR
- ACCESSORIES
- SALE

### 3.2 Filter Facets by Category

| Category | Available Filters |
|----------|------------------|
| **Tops** | Category (Halter Tops, Long Sleeve Tops, Going Out Tops, Singlets & Tanks), Occasion, Price, Colour, Size |
| **Dresses** | Category (Mini Dresses, Maxi Dresses, Linen Dresses), Occasion, Price, Colour, Size |
| **Bottoms** | Occasion, Price, Colour, Size |

**Key Insight**: **No Sleeve Style, Neckline, Fit, or Length filters** - these attributes are embedded in:
1. Product category (e.g., "Halter Tops", "Long Sleeve Tops")
2. Product title (e.g., "PUFF SLEEVE MAXI DRESS")
3. Product description

### 3.3 Occasion Categories
Glassons explicitly categorizes by occasion:
- **Casual** - highest count
- **Going Out** - significant category
- **Work** - smaller proportion
- **Active** - athletic/leisure

---

## 4. Data Distribution (from 14,661 products)

### 4.1 Top Categories by Product Count
| Category | Count |
|----------|-------|
| Tops | 5,391 |
| Skirts | 1,027 |
| Bottoms | 901 |
| Dresses | 717 |
| Bikini Bottoms | 715 |
| Shorts | 656 |
| Jumpers | 634 |
| Bikini Tops | 509 |

### 4.2 Neckline Distribution
| Value | Count | % |
|-------|-------|---|
| Crew | 1,225 | 15.2% |
| Scoop | 884 | 10.9% |
| Low Halter | 782 | 9.7% |
| Strapless | 670 | 8.3% |
| V-neck | 644 | 8.0% |
| Low Square | 624 | 7.7% |
| Plunge | 479 | 5.9% |
| Asymmetric | 477 | 5.9% |

**Key Insight**: "Plunge" (5.9%) and "Low" variants are common - reflects going-out/party focus.

### 4.3 Known Data Quality Issues
- No name-label mismatches detected in automated analysis
- Descriptions don't contain structured construction details

---

## 5. Image & Styling Guidelines (from website observation)

### 5.1 Primary Image Style
- **Background**: Clean studio (white/light grey)
- **Model poses**: Dynamic, lifestyle-oriented, selfie-style images prominent
- **Multiple images**: Front, back, detail, styled outfit shots
- **Model Demographics**: Young (18-25 appearance), diverse

### 5.2 Styling Features
- "GET SOME STYLING INSPIRATION" - UGC/social images
- "STYLE IT WITH" - outfit completion suggestions
- Color swatches shown for variants

### 5.3 Size Information
- NZ sizing: NZ 6, NZ 8, NZ 10, NZ 12, NZ 14, NZ 16
- Model info provided: "Our model wears size NZ 8 | Model Height: 170cm / 5'7""

---

## 6. Comparison with Ann Taylor

| Aspect | Glassons | Ann Taylor |
|--------|----------|------------|
| **Target Age** | 18-30 | 35-55 |
| **Price Range** | NZD $15-80 | £80-150 |
| **Top Fit** | Tight (40.5%) | Straight Cut (25.2%) |
| **Petite Range** | No | Yes |
| **Low Rise %** | 21.3% | 0.1% |
| **Description Style** | Brief, marketing | Detailed, construction |
| **Structured Fields** | No | Yes (Fit:, Length:, Hit:) |
| **Trust Hierarchy** | Title > Visual | Title > Description > Visual |
| **Sleeve Length Filter** | No | Yes |

---

## 7. Operational Recommendations

### 7.1 Trust Hierarchy for Glassons
1. **Title keywords** (highest priority) - if "puff", "cap", "long sleeve" in title
2. **Visual extraction** (high priority) - primary signal given sparse descriptions
3. **Description patterns** (lower priority) - brief, fewer signals than Ann Taylor

### 7.2 Auto-Commit Policy
| Condition | Action |
|-----------|--------|
| Title contains "puff sleeve" | Commit as PUFFED |
| Title contains "cap sleeve" | Commit as CAPPED |
| Title contains "long sleeve" | Set Sleeve Length = Long |
| Title contains "low rise" | Commit Waist as LOW RISE |
| Strap width classification | Never auto-commit (VLM limitation) |

### 7.3 Special Considerations
| Consideration | Notes |
|---------------|-------|
| **High strap variety** | Spaghetti vs Vest Strap vs Wide Strap - VLM may struggle |
| **Low Rise prevalence** | Unlike Ann Taylor, Low Rise is common (21.3%) |
| **Tight fit dominance** | "Tight" is default fit - don't over-apply "Body Skimming" |
| **Summer/Going-out focus** | High sleeveless/strapless rates expected |

---

## 8. Validation Checklist

Before deploying for Glassons:

- [ ] Verify title-driven sleeve labeling works
- [ ] Test strap width classification accuracy
- [ ] Validate Low Rise detection (significant for this brand)
- [ ] Ensure "Tight" vs "Body Skimming" distinction is correct
- [ ] Check Plunge/Low Square neckline detection

---

## 9. Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-01-24 | Initial brief from website research + automated analysis |

---

*This brief is derived from primary brand research and automated production data analysis.*
