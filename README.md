# Movie services preview

A standalone Python 3.11+ reimplementation of film search, rankings and watch reminders. Four fictional films, one local SQLite database and no external dependencies. The original distributed system, scraper, third-party assets and datasets are excluded.

Run `python -m unittest -v` for HTTP tests and `python catalog.py` to start the API. Open [search](http://127.0.0.1:8090/films?q=amber) in a browser. In PowerShell try

```powershell
Invoke-RestMethod http://127.0.0.1:8090/list -Method Post -ContentType application/json -Body '{"id":2,"stars":5}'
Invoke-RestMethod http://127.0.0.1:8090/list -Method Post -ContentType application/json -Body '{"id":2,"due":"2030-10-05"}'
Invoke-RestMethod http://127.0.0.1:8090/ranking
Invoke-RestMethod http://127.0.0.1:8090/reminders
```

Send null for stars or due to clear that field. Reminders are a sorted list without notifications. Single-user loopback demo. Keep demo.db local.
