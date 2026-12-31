# Tableau में डैशबोर्ड बनाने की गाइड

सामने [design.html](design.html) खुला रखें: Tableau में वही तीन पेज बनाने हैं। बटन और फील्ड के नाम अंग्रेज़ी में ही रखे हैं, क्योंकि Tableau में वैसे ही दिखेंगे।

## 1. CSV फाइलें

ताज़ी फाइलें यहाँ से डाउनलोड करें: **[data.zip](https://github.com/nitishkumaraashu/it-job-market/archive/refs/heads/data.zip)**। ये रोज़ सुबह अपने आप बनती हैं। ZIP खोलने पर `csv` फोल्डर में चारों फाइलें मिलेंगी।

इन्हें एक पक्के फोल्डर में रखें और हर बार उसी में बदलें, ताकि Tableau उन्हें ढूँढ सके।

| फाइल | एक लाइन का मतलब | काम |
|---|---|---|
| `jobs.csv` | एक खुली IT जॉब | मुख्य टेबल |
| `job_cities.csv` | एक जॉब + एक शहर | शहर वाला चार्ट और फिल्टर |
| `job_skills.csv` | एक जॉब + एक स्किल | स्किल वाले चार्ट |
| `daily_trend.csv` | एक दिन + एक श्रेणी | ट्रेंड लाइन |

## 2. डेटा जोड़ना

1. **Connect > Text file** से `jobs.csv` खोलें।
2. `job_cities.csv` को खींचकर `jobs` के पास छोड़ें। रिश्ता: `Role Id = Role Id`।
3. `job_skills.csv` के साथ भी यही करें, और उसे भी `jobs` से ही जोड़ें।
4. तीनों टेबल में `Role Id` का टाइप **String** होना चाहिए।
5. `daily_trend.csv` को **Data > New Data Source** से अलग जोड़ें।

टेबल पर डबल-क्लिक करके **Join** न बनाएँ। जॉइन में एक जॉब कई बार गिनी जाएगी।

## 3. Calculated fields

हर जगह `Role Id` **jobs** टेबल वाला लें।

| नाम | फॉर्मूला |
|---|---|
| `Roles` | `COUNTD([Role Id])` |
| `Share of roles` | `COUNTD([Role Id]) / MIN({ FIXED : COUNTD([Role Id]) })` |
| `Share in category` | `COUNTD([Role Id]) / MIN({ FIXED [Category] : COUNTD([Role Id]) })` |
| `Roles in category` | `{ FIXED [Category] : COUNTD([Role Id]) }` |
| `Recent roles` | `COUNTD(IF [Days Open] <= 30 THEN [Role Id] END)` |
| `Junior roles` | `COUNTD(IF [Level Order] <= 2 THEN [Role Id] END)` |

"SQL आता है तो और क्या सीखें" वाले चार्ट के लिए:

1. **Parameter** बनाएँ: नाम `Known Skill`, टाइप String, List, और **Add values from > Skill**। शुरुआती मान `SQL`।
2. `Has known skill` = `{ FIXED [Role Id] : MAX(IF [Skill] = [Known Skill] THEN 1 ELSE 0 END) }`
3. `Is other skill` = `[Skill] <> [Known Skill]`

## 4. फिल्टर

`City`, `Category` और `Level` के फिल्टर लगाएँ और हर एक पर:

- **Add to Context** चुनें। इसके बिना प्रतिशत गलत आएँगे, क्योंकि `FIXED` आम फिल्टर को नहीं मानता।
- **Apply to Worksheets > All Using This Data Source** चुनें।

## 5. चार्ट

सभी बार एक ही नीले रंग `#257DE0` में रखें।

**पेज 1: Market**

| चार्ट | Rows | Columns | और |
|---|---|---|---|
| 4 नंबर | | | Text पर `Roles`, `COUNTD([Company])`, `Recent roles`, `Junior roles` |
| Roles by category | `Category` | `Roles` | घटते क्रम में |
| Roles by experience | `Level` | `Roles` | Sort: Field > `Level Order`, Minimum |
| Open roles over time | `SUM(Open Roles)` | `Day` (Exact Date) | लाइन; `daily_trend` से |

**पेज 2: Skills**

| चार्ट | Rows | Columns | और |
|---|---|---|---|
| Most wanted skills | `Skill` | `Share of roles` | Top 15 by `Roles`; Null हटाएँ |
| What else is asked for | `Skill` | `Share of roles` | `Has known skill` = 1 (**Add to Context**), `Is other skill` = True, Top 12 |
| Skill × category | `Skill` | `Category` | Marks: Square; Color और Label पर `Share in category`; `Roles in category` कम से कम 15; Skill Top 12 |

**पेज 3: Companies and cities**

| चार्ट | Rows | Columns | और |
|---|---|---|---|
| Roles by city | `City` | `Roles` | घटते क्रम में |
| Companies with the most roles | `Company` | `Roles` | Top 12 |
| Newest roles | `Title`, `Company`, `Level`, `Posted On` | | Top 15 नई तारीख से; **Dashboard > Actions > Go to URL** में `<Url>` |

तीनों डैशबोर्ड का साइज़ **Fixed 1200 × 900** रखें और नीचे डेटा की सीमा वाला नोट ज़रूर लिखें (design.html के नीचे वाला)।

## 6. नंबर मिलाएँ

31 दिसंबर 2026 के डेटा पर Tableau में यही आना चाहिए:

| जाँच | सही जवाब |
|---|---|
| कुल `Roles` | 613 |
| Companies | 43 |
| Posted in the last 30 days | 125 |
| Junior roles | 43 |
| Python, `Share of roles` | 55% |
| SQL के साथ Python | 73% (173 में से 127) |
| Bengaluru | 417 |
| फिल्टर Bengaluru + Mid (3-5 yrs) | 131 roles, Python 60% |

- कुल 613 से ज़्यादा आए तो रिश्ते की जगह Join बन गया है।
- आखिरी लाइन में प्रतिशत गलत आए तो फिल्टर पर **Add to Context** छूट गया है।

## 7. नया डेटा

ZIP दोबारा डाउनलोड करके उसी फोल्डर की पुरानी CSV बदलें, Tableau में **Data > Refresh** करें और दोबारा पब्लिश करें। Tableau Public पर डाला गया सब कुछ सबको दिखता है।
