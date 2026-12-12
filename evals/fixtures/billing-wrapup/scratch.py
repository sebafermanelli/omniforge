from billing import repo, services
c = repo.connect()
print(services.total_due_cents(c))
print(services.total_due_cents(c, "EUR"))
