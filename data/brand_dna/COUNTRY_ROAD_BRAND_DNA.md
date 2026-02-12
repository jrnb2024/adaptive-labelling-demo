# Country Road Brand DNA Brief

**Version**: 1.0  
**Purpose**: Operational semantics for brand-specific attribute extraction and style translation

---

## 1. Brand Profile

### 1.1 Basic Information
| Field | Value |
|-------|-------|
| **Brand Name** | Country Road |
| **Parent Company** | TBD |
| **Primary Market** | AU |
| **Primary Department** | Female |

### 1.2 Target Customer Profile
| Dimension | Description |
|-----------|-------------|
| **Age Range** | TBD |
| **Body Focus** | Petite present; no Plus/Curvy |
| **Style Persona** | TBD |
| **Price Position** | TBD |
| **Lifestyle** | TBD |

### 1.3 Brand Voice & Values
- **Styling Philosophy**: TBD
- **Key Differentiators**: TBD
- **Avoided Associations**: TBD

---

## 2. Semantic Mappings

### 2.1 Fit Semantics

Top values from brand data:
- Standard (32.2%)
- Straight Cut (22.7%)
- Loose (10.1%)
- Body Skimming (6.2%)

**Brand-Specific Fit Rules (proposed)**:
- Prefer **Standard** and **Straight Cut** over “Fitted” unless explicitly indicated.
- Confirm whether “Tight” is ever used in official labeling.

### 2.2 Sleeve Style Semantics

Top values from brand data:
- Standard (63.4%)
- Sleeveless (12.1%)
- Balloon (6.2%)
- Vest Strap (5.4%)
- Capped (3.1%)
- Puffed (2.3%)

**Known rare values (<2%)**: Spaghetti Straps, Raglan, Angel, Asymmetric, Cape/Poncho, Dolman/Batwing, Strapless, Volant, Trumpet

**Brand-Specific Sleeve Rules (pending interview)**:
- Clarify Balloon vs Puffed distinction.
- Confirm whether title keywords (e.g., “Puff Sleeve”) are authoritative.

### 2.3 Neckline Semantics

Top values from brand data:
- Crew (37.1%)
- Round (13.4%)
- Open Collar (8.9%)
- V‑neck (8.5%)
- Classic Shirt Collar (7.9%)

**Brand-Specific Neckline Rules (pending interview)**:
- Define Crew vs Round vs Scoop hierarchy.
- Confirm treatment of Open Collar vs Classic Shirt Collar.

### 2.4 Length Semantics

Top values from brand data:
- Standard (56.5%)
- Mid Thigh (6.1%)
- Below The Bottom (5.6%)
- Calf (4.4%)
- On The Knee (3.6%)

**Brand-Specific Length Rules (pending interview)**:
- Clarify “Standard” usage across apparel vs accessories.

---

## 3. Interview Questions (Drafted)

See: `docs/brand_dna/country road_interview_brief.md`

---

## 4. Data Notes

- Total products analyzed: 24,648
- Primary categories: Tops, Dresses, Bags, Sweatshirts, Jumpers
- Known cross‑attribute conflict: Sleeve Style “Sleeveless” with non‑sleeveless Sleeve Length (4 items)

---

## 5. Next Steps

- Validate interview responses and replace TBD fields.
- Confirm brand policy for colour naming (especially Khaki/Olive/Tan families).
- Convert validated decisions into Brand DNA rules for the pipeline.
