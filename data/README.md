# data/

Contains the candidate profile consumed by the CV builder.

| File                   | Description                                      | Tracked |
|------------------------|--------------------------------------------------|---------|
| `profile.json`         | Your actual profile (personal data, experience)  | ❌ No   |
| `profile.example.json` | Schema template with placeholder values          | ✅ Yes  |

## Profile structure

```json
{
  "personal_info": { "name", "email", "phone", "location", "linkedin", ... },
  "professional_summary": { "default", "variations": { "technical", "management", "consulting" } },
  "psychological_profile": { "work_style", "core_motivators", "strengths", "growth_areas" },
  "experience": [ { "company", "title", "dates", "description", "keywords" } ],
  "education": [ ... ],
  "certifications": [ ... ],
  "skills": { "languages", "frameworks", "tools", "platforms" },
  "projects": [ ... ]
}
```

## Setup

```bash
cp data/profile.example.json data/profile.json
# Edit data/profile.json with your real information
```

`profile.json` is listed in `.gitignore` and will never be committed.
