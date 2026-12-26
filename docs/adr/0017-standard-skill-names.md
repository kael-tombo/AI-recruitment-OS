# ADR 0017 — A standard skill name comes from a stated rule, or not at all

- Status: Accepted
- Date: 2026-12-26
- Related: 0006, 0009

## Context

Two people write the same skill in different words. A public name lets them be compared.
A wrong name does harm: it says something about a person that they did not say.

## Decision

1. AIROS uses two public lists: ESCO 1.2.1 (13,939 skills, English and French names) and
   the software names of the O*NET 31.1 Database. ESCO is tried first.
2. Names are compared whole, apart from case and spaces. The rules, in order: the same
   name in ESCO; the same without the last words in brackets; the same name in the O*NET
   database; another name that ESCO lists; a spelling in AIROS' own alias table. No
   similarity score and no AI. ESCO's other names are often narrower: "Scrum" is one for
   "ICT project management methodologies". The page then says "Listed under".
3. When no rule finds a name, or several skills have it, AIROS says so and picks none.
4. Each claim stores the source, its version, the id, the rule and the words compared.
   The person's own words are never replaced. A correction is matched again.
5. The person sees the name and the rule. It is not shared, and not used for matching or
   scoring.

## Credits

Every page that shows a name also shows these.

- "This service uses the ESCO classification of the European Commission."
- "This page includes information from the O*NET 31.1 Database by the U.S. Department of
  Labor, Employment and Training Administration (USDOL/ETA), used under the CC BY 4.0
  license. O*NET® is a trademark of USDOL/ETA. AIROS has modified some of this
  information. USDOL/ETA has not approved, endorsed, or tested these modifications."

What AIROS changed in the O*NET data: it keeps only the software names with their element
id and name, once each. `backend/scripts/build_skill_names.py` makes the file.

## Consequences

- Many skills will have no standard name. How many is not measured.
- A name can be the same and mean something else: "Spark" finds SPARK, another language.
  The person has to notice.
- O*NET gives an id to a group of software, not to each program.
- Claims read before this change have no standard name until the person reviews them.
