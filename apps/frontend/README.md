# Frontend (Next.js)

Initial frontend for pcfacts.cn.

## Run (dev)

```bash
cd apps/frontend
npm install
npm run dev
```

Set backend base URL if needed:

```bash
NEXT_PUBLIC_API_BASE=http://localhost:8080
```

## Current Pages (MVP Skeleton)

- `/` home
- `/builder` build table and compatibility status
- `/pick/[category]?build_id=` part picker with Add action
- `/build/[id]`
- `/build/[id]/prices`
- `/policy/privacy`
- `/policy/terms`
- `/about/contact`
