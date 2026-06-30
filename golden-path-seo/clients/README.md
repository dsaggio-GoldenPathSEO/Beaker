# Clients Directory

Each client gets a folder named `<client-slug>/` containing:

```
clients/<client-slug>/
  ├── intake.md       # Intake form / discovery notes
  ├── notes.md        # Running meeting notes and observations
  ├── reports/        # Deliverables and reports
  └── assets/         # Screenshots, logos, etc.
```

The `client-slug` matches what's in the database (`clients.slug`), generated from the business name.

To create a new client folder:
```
python golden-path-seo/scripts/cli.py client add "Business Name" --city ...
```

Then manually create the folder:
```
mkdir golden-path-seo/clients/<slug>
```

Templates for intake forms and reports are in `golden-path-seo/templates/`.
