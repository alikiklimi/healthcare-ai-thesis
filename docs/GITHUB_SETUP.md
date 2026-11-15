# Repository and task management setup

1. GitHub -> New repository -> `healthcare-ai-thesis` -> **Private** -> create (do not initialize with README if pushing this starter).
2. Extract starter, then in directory:
   ```bash
   git init
   git add .
   git commit -m "chore: initial thesis scaffold and scope"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/healthcare-ai-thesis.git
   git push -u origin main
   ```
3. Invite Alice as collaborator (Settings -> Collaborators and teams). **Ensure Alice controls her dissertation artifacts and access.**
4. Create GitHub Project titled `Healthcare AI — Alice Thesis`.
5. Add status columns: `Backlog`, `Ready`, `In Progress`, `In Review`, `Done`; labels: `research`, `ml`, `backend`, `frontend`, `data`, `ethics`, `documentation`, `high-priority`, `optional`.
6. Copy issues from `docs/WEEK_1_TASKS.md`; assign owner and due date. Track support contributions explicitly.
7. Enable branch protection/PR reviews if available. Never upload patient data, secrets or unlicensed datasets.
