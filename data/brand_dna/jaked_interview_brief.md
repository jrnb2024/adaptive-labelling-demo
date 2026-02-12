# Brand DNA Interview Brief: Jaked

**Generated**: 2026-01-26T12:20:18.401186
**Purpose**: Validate automated analysis and capture brand-specific labeling conventions
**Duration**: ~1 hour

---

## Pre-Interview Summary

### Brand Overview
- **Total Products**: 2,576
- **Primary Department**: Female
- **Petite Range**: No
- **Plus/Curvy Range**: No

### Top Categories
- Sports Tops: 508
- Sports Sweatshirts: 424
- Sports Outerwear: 292
- Sports Swimsuits: 279
- Sports Equipment: 182
- Sports Bottoms: 163
- Sports Shorts: 135
- Sports Trousers: 134
- Swimsuits: 115
- Sports Bags: 86

---

## Attribute Distributions

### Sleeve Style
*8 unique values, 638 products*

| Value | Count | % |
|-------|-------|---|
| Standard | 445 | 69.7% |
| Vest Strap | 83 | 13.0% |
| Capped | 46 | 7.2% |
| Sleeveless | 39 | 6.1% |
| Spaghetti Straps | 11 | 1.7% |
| Raglan | 8 | 1.3% |
| Wide Strap | 4 | 0.6% |
| Balloon | 2 | 0.3% |

**Rare values (<2%)**: Spaghetti Straps, Raglan, Wide Strap, Balloon

### Sleeve Length
*4 unique values, 1,240 products*

| Value | Count | % |
|-------|-------|---|
| Long | 722 | 58.2% |
| Short | 343 | 27.7% |
| Sleeveless | 169 | 13.6% |
| Half | 6 | 0.5% |

**Rare values (<2%)**: Half

### Neckline
*20 unique values, 1,189 products*

| Value | Count | % |
|-------|-------|---|
| Crew | 331 | 27.8% |
| High | 257 | 21.6% |
| Scoop | 226 | 19.0% |
| Round | 84 | 7.1% |
| V-neck | 58 | 4.9% |
| Open Roll/High | 55 | 4.6% |
| Polo Shirt | 42 | 3.5% |
| Zip Opening | 32 | 2.7% |
| Low Square | 22 | 1.9% |
| Plunge | 22 | 1.9% |

**Rare values (<2%)**: Low Square, Plunge, Open Collar, Low Halter, Roll, Asymmetric, Button Down Shirt Collar, Wide Roll/Funnel, Classic Shirt Collar, High Halter

### Fit
*14 unique values, 1,863 products*

| Value | Count | % |
|-------|-------|---|
| Straight Cut | 798 | 42.8% |
| Tight | 248 | 13.3% |
| Standard | 226 | 12.1% |
| Slim Leg | 110 | 5.9% |
| Skinny/Tight Leg | 101 | 5.4% |
| Tapered | 100 | 5.4% |
| Body Skimming | 97 | 5.2% |
| Straight Leg | 93 | 5.0% |
| Loose | 39 | 2.1% |
| Wide Leg | 19 | 1.0% |

**Rare values (<2%)**: Wide Leg, Tailored/Fitted, Slim Fit, Baggy, Flares

### Style
*57 unique values, 2,424 products*

| Value | Count | % |
|-------|-------|---|
| T-shirt | 275 | 11.3% |
| Hoody | 224 | 9.2% |
| Top | 168 | 6.9% |
| Joggers | 133 | 5.5% |
| Standard | 130 | 5.4% |
| Tracksuit Top | 105 | 4.3% |
| Sweatshirt | 93 | 3.8% |
| Trunks | 88 | 3.6% |
| Puffa | 85 | 3.5% |
| Swimming Cap | 85 | 3.5% |

**Rare values (<2%)**: Rash Suit, Tracksuit, Beanie, Jersey, Rucksack, Tote, Short Shorts, Gilet, Cycling , Parka

### Length
*12 unique values, 1,674 products*

| Value | Count | % |
|-------|-------|---|
| Standard | 1,158 | 69.2% |
| Below The Bottom | 171 | 10.2% |
| Cropped | 87 | 5.2% |
| Mid Thigh | 71 | 4.2% |
| Ankle | 71 | 4.2% |
| Just Above The Knee | 55 | 3.3% |
| Short Shorts | 32 | 1.9% |
| Calf | 18 | 1.1% |
| On The Knee | 6 | 0.4% |
| Handle | 2 | 0.1% |

**Rare values (<2%)**: Short Shorts, Calf, On The Knee, Handle, Below The Knee, Mini

### Pattern
*16 unique values, 2,387 products*

| Value | Count | % |
|-------|-------|---|
| Plain | 1,124 | 47.1% |
| Brand Logo | 846 | 35.4% |
| Graphic/Slogan | 151 | 6.3% |
| Patterned/Print | 124 | 5.2% |
| Colourblock | 97 | 4.1% |
| Stripe | 21 | 0.9% |
| Paisley | 8 | 0.3% |
| Vertical Stripe | 3 | 0.1% |
| Floral | 3 | 0.1% |
| Animal Print | 2 | 0.1% |

**Rare values (<2%)**: Stripe, Paisley, Vertical Stripe, Floral, Animal Print, Camouflage, Character Print, Polka Dot, Pinstripe, Horizontal Stripe

### Waist
*3 unique values, 497 products*

| Value | Count | % |
|-------|-------|---|
| Mid/Regular Rise | 225 | 45.3% |
| High Rise | 223 | 44.9% |
| Low Rise | 49 | 9.9% |

---

## Potential Issues to Discuss

### Cross-Attribute Conflicts
- 2 items labeled 'Sleeveless' have non-sleeveless Sleeve Length

---

## Interview Questions

*Questions are ordered by priority. Aim to cover all Critical and High priority questions.*

### CRITICAL Priority

#### Q1. [sleeve_naming] When a product title includes a sleeve term (e.g., 'Puff Sleeve Dress'), should we always use that term as the Sleeve Style label, even if the visual construction might suggest something different?

**Context**: We found sleeve keywords in product titles. We need to know if the title is the authoritative source for sleeve style.

**Data Evidence**: Found sleeve keywords in titles: {'cap': 57}

**Suggested Responses**:
- [ ] Yes - title is authoritative for sleeve style
- [ ] No - visual construction takes precedence
- [ ] It depends on the specific term

**Notes**: _______________________

---

#### Q2. [philosophy] When visual appearance, product title, and description disagree about an attribute value, what's your trust hierarchy?

**Context**: This determines how we resolve conflicts in automated labeling.

**Data Evidence**: This is a foundational question for the labeling system.

**Suggested Responses**:
- [ ] Title > Description > Visual
- [ ] Description > Title > Visual
- [ ] Visual > Title > Description
- [ ] It depends on the attribute

**Notes**: _______________________

---

### HIGH Priority

#### Q3. [neckline] You use these round neckline variants: ['Crew', 'Scoop', 'Round']. What's the visual or measurement difference between them?

**Context**: These necklines are often confused. Clear definitions help labeling accuracy.

**Data Evidence**: Round neckline variants found: ['Crew', 'Scoop', 'Round']

**Suggested Responses**:
- [ ] Based on depth (Crew=highest, Round=middle, Scoop=deepest)
- [ ] Based on width (Scoop=widest, Crew=narrowest)
- [ ] We use them interchangeably
- [ ] Different contexts (Crew=knits, Scoop=wovens)

**Notes**: _______________________

---

### MEDIUM Priority

#### Q4. [marketing] Your descriptions use marketing terms like: ['versatile', 'chic', 'elegant', 'classic', 'modern']. Should any of these influence labeling, or are they purely marketing?

**Context**: Some brands use marketing terms that correlate with specific attributes.

**Data Evidence**: Marketing terms found: ['versatile', 'chic', 'elegant', 'classic', 'modern']

**Suggested Responses**:
- [ ] These are purely marketing - ignore for labeling
- [ ] Some terms indicate specific styles (which ones?)
- [ ] These describe fit/style and should influence labels

**Notes**: _______________________

---

#### Q5. [category_rules] Your top categories are: ['Sports Tops', 'Sports Sweatshirts', 'Sports Outerwear', 'Sports Swimsuits', 'Sports Equipment']. Do different categories have different labeling conventions? For example, does 'Relaxed' mean something different for Tops vs Pants?

**Context**: Category-specific semantics can cause cross-category inconsistency.

**Data Evidence**: Top categories: ['Sports Tops', 'Sports Sweatshirts', 'Sports Outerwear', 'Sports Swimsuits', 'Sports Equipment']

**Suggested Responses**:
- [ ] Labels are consistent across categories
- [ ] Some attributes vary by category (which ones?)
- [ ] Each category has its own conventions

**Notes**: _______________________

---

## Post-Interview Actions

- [ ] Update Brand DNA Brief with confirmed conventions
- [ ] Create attribute mapping rules based on answers
- [ ] Flag any labeling corrections needed
- [ ] Schedule follow-up if needed

---

*Generated by Brand DNA Analyzer*