/**
 * app.js — dashboard page logic for AI Task Manager
 */

document.addEventListener('DOMContentLoaded', async () => {
  // Redirect to login if not authenticated
  if (!localStorage.getItem('access_token')) {
    window.location.href = '/login/';
    return;
  }

  const user = await API.me();
  if (!user) return;

  document.getElementById('nav-username').textContent = user.username;

  await loadStats();
  await loadTasks();

  // Add task form
  document.getElementById('add-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const title = document.getElementById('task-title').value.trim();
    const desc  = document.getElementById('task-desc').value.trim();
    if (!title) return;

    const btn = document.getElementById('add-btn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> AI is thinking...';

    const [ok, data] = await API.createTask(title, desc);
    btn.disabled = false;
    btn.innerHTML = '✦ Add with AI';

    if (ok) {
      document.getElementById('task-title').value = '';
      document.getElementById('task-desc').value = '';
      await loadStats();
      await loadTasks();
    } else {
      showAlert('add-alert', 'Could not add task. Please try again.', 'error');
    }
  });

  // Filters
  document.getElementById('search-input').addEventListener('input', debounce(loadTasks, 400));
  document.getElementById('status-filter').addEventListener('change', loadTasks);
  document.getElementById('priority-filter').addEventListener('change', loadTasks);

  // Logout
  document.getElementById('logout-btn').addEventListener('click', () => {
    localStorage.clear();
    window.location.href = '/login/';
  });
});

async function loadStats() {
  const data = await API.getStats();
  if (!data) return;
  document.getElementById('stat-total').textContent = data.total;
  document.getElementById('stat-done').textContent  = data.done;
  document.getElementById('stat-pending').textContent = data.total - data.done;
}

async function loadTasks() {
  const params = {};
  const search   = document.getElementById('search-input').value.trim();
  const status   = document.getElementById('status-filter').value;
  const priority = document.getElementById('priority-filter').value;
  if (search)   params.search   = search;
  if (status)   params.status   = status;
  if (priority) params.priority = priority;

  const tasks = await API.getTasks(params);
  renderTasks(tasks);
}

function renderTasks(tasks) {
  const list = document.getElementById('task-list');
  if (tasks.length === 0) {
    list.innerHTML = `
      <div class="empty-state">
        <div class="icon">📋</div>
        <p>No tasks found. Add one above and let AI categorize it!</p>
      </div>`;
    return;
  }

  list.innerHTML = tasks.map(t => `
    <div class="task-card ${t.status === 'done' ? 'done' : ''}" id="task-${t.id}">
      <div class="task-check ${t.status === 'done' ? 'checked' : ''}"
           onclick="toggleDone(${t.id}, '${t.status}')" title="Toggle complete">
        ${t.status === 'done' ? '✓' : ''}
      </div>
      <div class="task-body">
        <div class="task-title">
          <span>${escHtml(t.title)}</span>
          <span class="badge badge-${t.priority}">${t.priority}</span>
          ${t.category_name ? `<span class="badge badge-cat">${escHtml(t.category_name)}</span>` : ''}
        </div>
        ${t.description ? `<div class="task-desc">${escHtml(t.description)}</div>` : ''}
        <div class="task-meta">
          <select class="status-select" onchange="changeStatus(${t.id}, this.value)">
            <option value="todo"        ${t.status==='todo'?'selected':''}>To Do</option>
            <option value="in_progress" ${t.status==='in_progress'?'selected':''}>In Progress</option>
            <option value="done"        ${t.status==='done'?'selected':''}>Done</option>
          </select>
          ${t.suggested_deadline ? `<span>📅 ${t.suggested_deadline}</span>` : ''}
          <span>🕑 ${timeAgo(t.created_at)}</span>
        </div>
        ${t.ai_suggestion ? `
          <div class="task-ai">
            <span>✦</span>
            <span>${escHtml(t.ai_suggestion)}</span>
          </div>` : ''}
      </div>
      <div class="task-actions">
        <button class="btn btn-ghost btn-sm" onclick="regenAI(${t.id})" title="Re-run AI">↻</button>
        <button class="btn btn-danger" onclick="deleteTask(${t.id})">Delete</button>
      </div>
    </div>
  `).join('');
}

async function toggleDone(id, currentStatus) {
  const newStatus = currentStatus === 'done' ? 'todo' : 'done';
  await API.updateTask(id, { status: newStatus });
  await loadStats();
  await loadTasks();
}

async function changeStatus(id, status) {
  await API.updateTask(id, { status });
  await loadStats();
  await loadTasks();
}

async function deleteTask(id) {
  if (!confirm('Delete this task?')) return;
  const ok = await API.deleteTask(id);
  if (ok) {
    await loadStats();
    await loadTasks();
  }
}

async function regenAI(id) {
  const [ok, data] = await API.regenerate(id);
  if (ok) await loadTasks();
}

// ─── Utilities ───────────────────────────────────────────────────────────────

function escHtml(str) {
  return String(str)
    .replace(/&/g,'&amp;').replace(/</g,'&lt;')
    .replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function timeAgo(dateStr) {
  const diff = Date.now() - new Date(dateStr).getTime();
  const m = Math.floor(diff / 60000);
  if (m < 1) return 'just now';
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h ago`;
  return `${Math.floor(h / 24)}d ago`;
}

function debounce(fn, ms) {
  let t;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
}

function showAlert(id, msg, type) {
  const el = document.getElementById(id);
  if (!el) return;
  el.className = `alert alert-${type}`;
  el.textContent = msg;
  el.style.display = 'block';
  setTimeout(() => { el.style.display = 'none'; }, 4000);
}
