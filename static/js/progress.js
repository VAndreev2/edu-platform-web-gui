// Initialise page interactions once the DOM is ready
document.addEventListener('DOMContentLoaded', () => {
	const body = document.body

	// reduced motion
	if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
		body.classList.add('page-loaded')
	} else {
		window.requestAnimationFrame(() => body.classList.add('page-loaded'))
	}

	// Static asset paths (Jinja2-safe)
	const ICON_BLUE = body.dataset.iconBlue || 'img/mark_blue.svg'
	const AVATAR = body.dataset.avatar || 'img/avatar.png'

	/* --------- Circular progress setup --------- */
	const progressCard = document.querySelector('.progress-card')
	const progressCircle = progressCard?.querySelector('.progress-circle')
	const percentValueEl = progressCard?.querySelector('.percent-value')
	const doneSpan = progressCard?.querySelector('.done')
	const totalSpan = progressCard?.querySelector('.total')

	if (progressCard && progressCircle && percentValueEl) {
		const radius = parseFloat(progressCircle.getAttribute('r'))
		const circumference = 2 * Math.PI * radius
		progressCircle.style.strokeDasharray = `${circumference} ${circumference}`

		function setProgress(percent) {
			const offset = circumference - (percent / 100) * circumference
			progressCircle.style.strokeDashoffset = offset
			percentValueEl.textContent = String(percent)
		}

		function updateCounts() {
			const done = parseInt(doneSpan?.textContent || '0', 10)
			const total = parseInt(totalSpan?.textContent || '0', 10)

			const percent = total === 0 ? 0 : Math.round((done / total) * 100)
			setProgress(percent)
		}

		// init
		updateCounts()
	}

	/* --------- Tasks list initialisation --------- */
	const tasksCard = document.querySelector('.tasks-card')
	const tasksList = tasksCard?.querySelector('.tasks-list')
	const tasksScript = document.getElementById('progress-tasks')

	let tasksData = []

	if (tasksScript) {
		try {
			tasksData = JSON.parse(tasksScript.textContent)
		} catch (e) {
			console.error('Invalid tasks JSON', e)
		}
	}
	const TASKS_PER_MONTH = 3
	const TOTAL_MONTHS = Math.ceil(tasksData.length / TASKS_PER_MONTH)
	let currentMonthIndex = 0
	let isOverPlan = false

	function renderCurrentMonthTasks() {
		tasksList.innerHTML = ''

		const done = parseInt(doneSpan?.textContent || '0', 10)

		// ВСЕ задания выполнены
		if (done >= tasksData.length) {
			const empty = document.createElement('div')
			empty.className = 'empty-message'
			empty.textContent = 'Ближайших шагов нет — все задания выполнены'
			tasksList.appendChild(empty)
			return
		}

		const start = currentMonthIndex * TASKS_PER_MONTH
		const end = start + TASKS_PER_MONTH
		// обычный режим: есть задачи для этого месяца
		if (currentMonthIndex < TOTAL_MONTHS) {
			const monthTasks = tasksData.slice(start, end)

			monthTasks.forEach((task, idx) => {
				const globalIndex = start + idx
				createTaskItem(task, globalIndex)
			})

			return
		}
	}

	tasksList.innerHTML = ''

	if (Array.isArray(tasksData) && tasksData.length > 0) {
		renderCurrentMonthTasks()
	} else {
		const empty = document.createElement('div')
		empty.className = 'empty-message'
		empty.textContent = 'Нет ближайших шагов'
		tasksList.appendChild(empty)
	}

	function safeParseJSON(value, fallback) {
		try {
			return JSON.parse(value)
		} catch {
			return fallback
		}
	}

	// --- Modal logic (адаптировано под description из JSON) ---
	const overlay = document.querySelector('.modal-overlay')
	const modalBody = overlay?.querySelector('.modal-body')
	const approveBtn = overlay?.querySelector('.approve-button')
	const cancelBtn = overlay?.querySelector('.cancel-button')
	const closeBtn = overlay?.querySelector('.modal-close')
	let pendingTask = null
	let pendingIndex = null

	function openModal(task, idx) {
		pendingTask = task
		pendingIndex = idx
		if (!overlay || !modalBody) return

		overlay.classList.remove('hidden')
		overlay.classList.add('active')

		// Сборка контента из task.description (ваши 3 пункта)
		const steps = Array.isArray(task.description) ? task.description : []
		modalBody.innerHTML = `
    <div class="gpt-tips-box">
      <div class="gpt-tips-title">
        GPT советует <strong>следующие шаги на этом этапе:</strong>
      </div>
      <ul class="gpt-checklist">
        ${steps
					.map(
						s =>
							`<li><img src="${ICON_BLUE}" alt="" class="check-icon">${escapeHtml(
								s,
							)}</li>`,
					)
					.join('')}
      </ul>
    </div>
    <div class="gpt-footer-message">
      <img src="${AVATAR}" class="gpt-avatar" alt="GPT" />
      <span>Удачи! Всё получится. Ты в теме!</span>
    </div>
  `

		document.addEventListener('keydown', escHandler)
	}
	function closeModal() {
		if (!overlay) return
		overlay.classList.remove('active')
		setTimeout(() => overlay.classList.add('hidden'), 200)
		document.removeEventListener('keydown', escHandler)
	}
	function escapeHtml(str) {
		return String(str)
			.replaceAll('&', '&amp;')
			.replaceAll('<', '&lt;')
			.replaceAll('>', '&gt;')
			.replaceAll('"', '&quot;')
			.replaceAll("'", '&#39;')
	}
	cancelBtn?.addEventListener('click', closeModal)
	closeBtn?.addEventListener('click', closeModal)
	approveBtn?.addEventListener('click', () => {
		if (!pendingTask) return

		// 1) меняем статус
		pendingTask.status = 'started'

		// 2) обновляем кнопку в списке
		const li = tasksList.querySelector(
			`.task-item[data-index="${pendingIndex}"]`,
		)
		if (li) {
			li.dataset.status = 'started'
			const action = li.querySelector('.task-action')
			if (action) action.textContent = 'Завершить'
		}

		closeModal()
	})
	overlay?.addEventListener('click', e => {
		if (e.target === overlay) closeModal()
	})

	function escHandler(e) {
		if (e.key === 'Escape') closeModal()
	}

	const modalOverlay = document.querySelector('.modal-overlay')
	const modalClose = document.querySelector('.modal-close')
	const modalCancel = document.querySelector('.cancel-button')

	;[modalClose, modalCancel, modalOverlay].forEach(el => {
		if (!el) return
		el.addEventListener('click', e => {
			if (e.target === modalOverlay || el !== modalOverlay) {
				modalOverlay.classList.add('hidden')
			}
		})
	})

	function completeTask(li, task) {
		li.classList.add('removing')
		li.addEventListener(
			'transitionend',
			() => {
				li.remove()
				task.status = 'done'

				// Увеличиваем счетчик выполненных и обновляем круг
				const doneNow = parseInt(doneSpan?.textContent || '0', 10) + 1
				if (doneSpan) doneSpan.textContent = String(doneNow)
				updateCounts()
				updateMonthsProgress()
				if (doneNow % TASKS_PER_MONTH === 0) {
					currentMonthIndex += 1
					renderCurrentMonthTasks()
				}
			},
			{ once: true },
		)
	}

	function createTaskItem(task, idx) {
		if (!task.status) task.status = 'new'
		const li = document.createElement('li')
		li.classList.add('task-item')
		li.dataset.index = String(idx)
		li.dataset.status = task.status || 'new'

		const left = document.createElement('div')
		left.classList.add('task-left')

		const icon = document.createElement('img')
		icon.src = ICON_BLUE
		icon.alt = ''
		left.appendChild(icon)

		const info = document.createElement('div')
		info.classList.add('task-info')

		const title = document.createElement('div')
		title.classList.add('task-title')
		title.textContent = task.title || 'Без названия'
		info.appendChild(title)

		if (task.duration_minutes) {
			const dur = document.createElement('div')
			dur.classList.add('task-duration')
			dur.textContent = `${task.duration_minutes} минут`
			info.appendChild(dur)
		}

		left.appendChild(info)
		li.appendChild(left)

		const action = document.createElement('button')
		action.classList.add('task-action')
		action.textContent = task.status === 'started' ? 'Завершить' : 'Начать'
		li.appendChild(action)

		action.addEventListener('click', e => {
			e.stopPropagation()

			if (task.status === 'new') {
				openModal(task, idx)
			} else if (task.status === 'started') {
				completeTask(li, task)
			}
		})

		tasksList.appendChild(li)
	}

	/* --------- Monthly progress initialisation --------- */
	const monthsCard = document.querySelector('.months-card')
	const monthWrapper = monthsCard?.querySelector('.months-chart')

	function initMonths() {
		if (!monthsCard || !monthWrapper) return

		const raw = monthsCard.dataset.months || '0,0,0,0,0,0'
		const data = raw.split(',').map(v => Number.parseFloat(v.trim()) || 0)

		const monthLabels = ['Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн']
		monthWrapper.innerHTML = ''

		data.forEach((val, i) => {
			const wrapper = document.createElement('div')
			wrapper.classList.add('month-container')

			const valueSpan = document.createElement('span')
			valueSpan.classList.add('month-value')
			valueSpan.textContent = `${val}%`

			const bar = document.createElement('div')
			bar.classList.add('month-bar')

			// ВАЖНО: высоту бара визуально ограничиваем 100%,
			// но значение оставляем как есть (в эталоне может быть 200%).
			const heightVal = Math.max(0, Math.min(100, val))
			bar.style.height = heightVal > 0 ? `${heightVal}%` : '6px'

			const label = document.createElement('span')
			label.classList.add('month-label')
			label.textContent = monthLabels[i] || `М${i + 1}`

			wrapper.appendChild(valueSpan)
			wrapper.appendChild(bar)
			wrapper.appendChild(label)
			monthWrapper.appendChild(wrapper)
		})
	}

	initMonths()
	function updateMonthsProgress() {
		if (!monthsCard || !monthWrapper) return

		const done = parseInt(doneSpan?.textContent || '0', 10)
		const tasksPerMonth = 3
		const totalMonths = 6
		const totalTasks = tasksPerMonth * totalMonths

		const data = new Array(totalMonths).fill(0)

		// ✅ ВСЕ задания выполнены
		if (done >= totalTasks) {
			for (let i = 0; i < totalMonths; i++) {
				data[i] = 100
			}
		} else {
			const currentMonthIndex = Math.floor(done / tasksPerMonth)
			const doneInCurrentMonth = done % tasksPerMonth
			const monthPercent = Math.round(
				(doneInCurrentMonth / tasksPerMonth) * 100,
			)

			for (let i = 0; i < currentMonthIndex; i++) {
				data[i] = 100
			}
			data[currentMonthIndex] = monthPercent
		}

		monthsCard.dataset.months = data.join(',')

		const bars = monthWrapper.querySelectorAll('.month-bar')
		const labels = monthWrapper.querySelectorAll('.month-value')

		data.forEach((val, i) => {
			if (bars[i]) bars[i].style.height = val > 0 ? `${val}%` : '6px'
			if (labels[i]) labels[i].textContent = `${val}%`
		})
	}
})
