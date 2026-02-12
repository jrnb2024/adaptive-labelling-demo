# Jaked Brand DNA Brief

**Version**: 1.0  
**Purpose**: Operational semantics for brand-specific attribute extraction and style translation

---

## 1. Brand Profile

### 1.1 Basic Information
| Field | Value |
|-------|-------|
| **Brand Name** | Jaked |
| **Parent Company** | TBD |
| **Primary Market** | TBD |
| **Primary Department** | Female |

### 1.2 Target Customer Profile
| Dimension | Description |
|-----------|-------------|
| **Age Range** | TBD |
| **Body Focus** | Standard / Athletic |
| **Style Persona** | Sport / Performance |
| **Price Position** | TBD |
| **Lifestyle** | Active / Sport |

### 1.3 Brand Voice & Values
- **Styling Philosophy**: TBD
- **Key Differentiators**: Sport performance focus, high share of sports categories
- **Avoided Associations**: TBD

---

## 2. Semantic Mappings

### 2.1 Fit Semantics

Top values from brand data:
- Straight Cut (42.8%)
- Tight (13.3%)
- Standard (12.1%)
- Slim Leg (5.9%)
- Skinny/Tight Leg (5.4%)
- Tapered (5.4%)

**Brand-Specific Fit Rules (proposed)**:
- Sports bottoms favor **Straight Cut** and **Tight**; verify if “Tight” should map to “Body Skimming” in non‑sport contexts.

### 2.2 Sleeve Style Semantics

Top values from brand data:
- Standard (69.7%)
- Vest Strap (13.0%)
- Capped (7.2%)
- Sleeveless (6.1%)

**Rare values (<2%)**: Spaghetti Straps, Raglan, Wide Strap, Balloon

**Brand-Specific Sleeve Rules (pending interview)**:
- Confirm if title sleeve terms should be authoritative.

### 2.3 Neckline Semantics

Top values from brand data:
- Crew (27.8%)
- High (21.6%)
- Scoop (19.0%)
- Round (7.1%)
- V‑neck (4.9%)
- Open Roll/High (4.6%)

**Brand-Specific Neckline Rules (pending interview)**:
- Clarify Crew vs Round vs Scoop definitions.

### 2.4 Length Semantics

Top values from brand data:
- Standard (69.2%)
- Below The Bottom (10.2%)
- Cropped (5.2%)
- Mid Thigh (4.2%)
- Ankle (4.2%)

---

## 3. Interview Questions (Drafted)

See: `docs/brand_dna/jaked_interview_brief.md`

---

## 4. Data Notes

- Total products analyzed: 2,576
- Primary categories: Sports Tops, Sports Sweatshirts, Sports Outerwear, Sports Swimsuits
- Cross‑attribute conflict: 2 items labeled ‘Sleeveless’ with non‑sleeveless Sleeve Length

---

## 5. Next Steps

- Validate interview responses and replace TBD fields
- Confirm whether marketing terms influence labeling
- Convert validated rules into Brand DNA overrides
