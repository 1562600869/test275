const API_BASE = '/api';
let currentSessionId = null;
let tablesData = [];
let membersData = [];

document.addEventListener('DOMContentLoaded', () => {
    initTabs();
    updateDateTime();
    setInterval(updateDateTime, 1000);
    loadTables();
    loadMembers();
    loadReservations();
    loadSessions();
    initStatsDate();
});

function initTabs() {
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            btn.classList.add('active');
            document.getElementById(btn.dataset.tab).classList.add('active');
        });
    });
}

function updateDateTime() {
    const now = new Date();
    document.getElementById('datetime').textContent = now.toLocaleString('zh-CN');
}

function initStatsDate() {
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('statsDate').value = today;
    loadStatistics();
}

async function loadTables() {
    try {
        const res = await fetch(`${API_BASE}/tables`);
        tablesData = await res.json();
        renderTables();
    } catch (e) {
        console.error('加载桌台失败:', e);
    }
}

function renderTables() {
    const grid = document.getElementById('tablesGrid');
    grid.innerHTML = tablesData.map(table => `
        <div class="table-card ${table.table_type === '贵宾台' ? 'vip' : ''} status-${table.status}">
            <div class="table-number">${table.table_number}</div>
            <div class="table-type">${table.table_type}</div>
            <div class="table-status ${table.status}">${table.status}</div>
            <div class="table-actions">
                ${table.status === '空闲' ? `
                    <button class="btn btn-success" onclick="showStartSessionModal(${table.id}, '${table.table_number}')">开台</button>
                ` : table.status === '使用中' ? `
                    <button class="btn btn-danger" onclick="showEndSessionModal(${table.id})">结台</button>
                ` : `
                    <button class="btn btn-warning" onclick="setTableStatus(${table.id}, '空闲')">恢复</button>
                `}
                ${table.status !== '使用中' ? `
                    <button class="btn btn-warning" onclick="setTableStatus(${table.id}, '${table.status === '维护' ? '空闲' : '维护'}')">
                        ${table.status === '维护' ? '恢复' : '维护'}
                    </button>
                ` : ''}
            </div>
        </div>
    `).join('');
}

async function setTableStatus(tableId, status) {
    try {
        await fetch(`${API_BASE}/tables/${tableId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status })
        });
        loadTables();
    } catch (e) {
        console.error('更新状态失败:', e);
    }
}

async function loadMembers() {
    try {
        const res = await fetch(`${API_BASE}/members`);
        membersData = await res.json();
        renderMembers();
        updateMemberSelects();
    } catch (e) {
        console.error('加载会员失败:', e);
    }
}

function renderMembers() {
    const list = document.getElementById('membersList');
    list.innerHTML = membersData.map(member => `
        <div class="member-card">
            <div class="member-info">
                <div class="member-name">
                    ${member.name}
                    <span class="member-level ${member.level}">${member.level}</span>
                </div>
                <div class="member-details">
                    ${member.phone} | 积分: ${member.points} | 有效期: ${member.expiry_date || '无'}
                </div>
            </div>
            <div class="member-balance">¥${member.balance}</div>
            <div class="member-actions">
                <button class="btn btn-primary" onclick="showRechargeModal(${member.id})">充值</button>
                <button class="btn btn-success" onclick="showMemberDetail(${member.id})">详情</button>
            </div>
        </div>
    `).join('');
}

function updateMemberSelects() {
    const startSelect = document.getElementById('startMemberId');
    const reservationMemberSelect = document.getElementById('reservationMemberId');
    
    const options = membersData.map(m => `<option value="${m.id}">${m.name} (${m.phone})</option>`).join('');
    
    startSelect.innerHTML = '<option value="">散客</option>' + options;
    reservationMemberSelect.innerHTML = options;
}

function updateTableSelects() {
    const reservationTableSelect = document.getElementById('reservationTableId');
    reservationTableSelect.innerHTML = tablesData
        .filter(t => t.status === '空闲')
        .map(t => `<option value="${t.id}">${t.table_number} (${t.table_type})</option>`)
        .join('');
}

async function loadReservations() {
    try {
        const res = await fetch(`${API_BASE}/reservations`);
        const reservations = await res.json();
        renderReservations(reservations);
    } catch (e) {
        console.error('加载预约失败:', e);
    }
}

function renderReservations(reservations) {
    const list = document.getElementById('reservationsList');
    list.innerHTML = reservations.map(r => `
        <div class="reservation-card">
            <div class="reservation-info">
                <div class="member-name">${r.table_number} - ${r.member_name}</div>
                <div class="member-details">
                    ${r.date} ${r.start_time} - ${r.end_time}
                </div>
            </div>
            <span class="reservation-status ${r.status}">${r.status}</span>
            ${r.status === '待生效' ? `
                <button class="btn btn-danger" onclick="cancelReservation(${r.id})">取消</button>
            ` : ''}
        </div>
    `).join('');
}

async function loadSessions() {
    try {
        const res = await fetch(`${API_BASE}/sessions`);
        const sessions = await res.json();
        renderSessions(sessions);
    } catch (e) {
        console.error('加载消费记录失败:', e);
    }
}

function renderSessions(sessions) {
    const list = document.getElementById('sessionsList');
    list.innerHTML = sessions.map(s => `
        <div class="session-card">
            <div class="session-info">
                <div class="member-name">${s.table_number} - ${s.member_name || '散客'}</div>
                <div class="member-details">
                    开始: ${formatDateTime(s.start_time)}
                    ${s.end_time ? `| 结束: ${formatDateTime(s.end_time)}` : ''}
                </div>
            </div>
            <span class="session-status ${s.status}">${s.status}</span>
            ${s.status === '已结束' ? `<div class="member-balance">¥${s.total_cost}</div>` : ''}
        </div>
    `).join('');
}

function formatDateTime(isoStr) {
    return new Date(isoStr).toLocaleString('zh-CN');
}

async function loadStatistics() {
    const date = document.getElementById('statsDate').value;
    try {
        const res = await fetch(`${API_BASE}/statistics/${date}`);
        const stats = await res.json();
        
        document.getElementById('dailyRevenue').textContent = `¥${stats.daily_revenue}`;
        
        document.getElementById('tableUsage').innerHTML = stats.table_usage.map(u => `
            <div class="usage-item">
                <span>${u.table_number}</span>
                <span>${u.total_minutes || 0} 分钟</span>
            </div>
        `).join('');
        
        document.getElementById('memberRanking').innerHTML = stats.member_ranking.map((r, i) => `
            <div class="ranking-item">
                <span>${i + 1}. ${r.name}</span>
                <span>¥${r.total_spent}</span>
            </div>
        `).join('') || '<div style="color:#999">暂无数据</div>';
    } catch (e) {
        console.error('加载统计失败:', e);
    }
}

function showMemberModal() {
    document.getElementById('memberModal').classList.add('active');
}

function showRechargeModal(memberId) {
    document.getElementById('rechargeMemberId').value = memberId;
    document.getElementById('rechargeModal').classList.add('active');
}

function showStartSessionModal(tableId, tableNumber) {
    document.getElementById('startTableId').value = tableId;
    document.getElementById('startTableNumber').value = tableNumber;
    document.getElementById('startSessionModal').classList.add('active');
}

function showReservationModal() {
    updateTableSelects();
    document.getElementById('reservationDate').value = new Date().toISOString().split('T')[0];
    document.getElementById('reservationModal').classList.add('active');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
}

async function registerMember(e) {
    e.preventDefault();
    const data = {
        name: document.getElementById('memberName').value,
        phone: document.getElementById('memberPhone').value,
        level: document.getElementById('memberLevel').value,
        expiry_date: document.getElementById('memberExpiry').value || null
    };
    
    try {
        const res = await fetch(`${API_BASE}/members`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        const result = await res.json();
        if (result.error) {
            alert(result.error);
        } else {
            alert('注册成功！');
            closeModal('memberModal');
            loadMembers();
        }
    } catch (e) {
        console.error('注册失败:', e);
    }
}

async function rechargeMember(e) {
    e.preventDefault();
    const data = {
        member_id: parseInt(document.getElementById('rechargeMemberId').value),
        amount: parseInt(document.getElementById('rechargeAmount').value)
    };
    
    try {
        await fetch(`${API_BASE}/members/recharge`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        alert('充值成功！');
        closeModal('rechargeModal');
        loadMembers();
    } catch (e) {
        console.error('充值失败:', e);
    }
}

async function startSession(e) {
    e.preventDefault();
    const tableId = parseInt(document.getElementById('startTableId').value);
    const memberId = document.getElementById('startMemberId').value;
    
    try {
        const res = await fetch(`${API_BASE}/sessions/start`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                table_id: tableId,
                member_id: memberId ? parseInt(memberId) : null
            })
        });
        const result = await res.json();
        if (result.error) {
            alert(result.error);
        } else {
            alert('开台成功！');
            closeModal('startSessionModal');
            loadTables();
            loadSessions();
        }
    } catch (e) {
        console.error('开台失败:', e);
    }
}

async function showEndSessionModal(tableId) {
    try {
        const sessionsRes = await fetch(`${API_BASE}/sessions`);
        const sessions = await sessionsRes.json();
        const session = sessions.find(s => s.table_id === tableId && s.status === '进行中');
        
        if (session) {
            currentSessionId = session.id;
            const startTime = new Date(session.start_time);
            const now = new Date();
            const diffMinutes = Math.floor((now - startTime) / 60000);
            
            const table = tablesData.find(t => t.id === tableId);
            const hour = now.getHours();
            let rate = table.rate;
            if (hour >= 18 && hour < 22) {
                rate = Math.floor(rate * 1.5);
            }
            
            let infoHtml = `
                <p><strong>桌台:</strong> ${session.table_number}</p>
                <p><strong>会员:</strong> ${session.member_name || '散客'}</p>
                <p><strong>开始时间:</strong> ${formatDateTime(session.start_time)}</p>
                <p><strong>已用时:</strong> ${diffMinutes} 分钟</p>
                <p><strong>费率:</strong> ¥${rate}/分钟${hour >= 18 && hour < 22 ? ' (晚高峰×1.5)' : ''}</p>
                <p><strong>预计费用:</strong> ¥${diffMinutes * rate}</p>
            `;
            
            document.getElementById('endSessionInfo').innerHTML = infoHtml;
            
            const pointsGroup = document.getElementById('usePointsGroup');
            if (session.member_id) {
                const member = membersData.find(m => m.id === session.member_id);
                pointsGroup.style.display = 'block';
                document.getElementById('usePoints').checked = false;
                pointsGroup.querySelector('label').innerHTML = `<input type="checkbox" id="usePoints"> 使用积分抵扣 (当前${member.points}积分 = ¥${Math.floor(member.points / 100)})`;
            } else {
                pointsGroup.style.display = 'none';
            }
            
            document.getElementById('endSessionModal').classList.add('active');
        }
    } catch (e) {
        console.error('获取会话信息失败:', e);
    }
}

async function confirmEndSession() {
    try {
        const res = await fetch(`${API_BASE}/sessions/end`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: currentSessionId,
                use_points: document.getElementById('usePoints').checked
            })
        });
        const result = await res.json();
        if (result.error) {
            alert(result.error);
        } else {
            alert(`结台成功！费用: ¥${result.total_cost}${result.points_used ? ` (使用${result.points_used}积分)` : ''}`);
            closeModal('endSessionModal');
            loadTables();
            loadMembers();
            loadSessions();
        }
    } catch (e) {
        console.error('结台失败:', e);
    }
}

async function createReservation(e) {
    e.preventDefault();
    const data = {
        table_id: parseInt(document.getElementById('reservationTableId').value),
        member_id: parseInt(document.getElementById('reservationMemberId').value),
        date: document.getElementById('reservationDate').value,
        start_time: document.getElementById('reservationStartTime').value,
        end_time: document.getElementById('reservationEndTime').value
    };
    
    try {
        const res = await fetch(`${API_BASE}/reservations`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        const result = await res.json();
        if (result.error) {
            alert(result.error);
        } else {
            alert('预约成功！');
            closeModal('reservationModal');
            loadReservations();
        }
    } catch (e) {
        console.error('预约失败:', e);
    }
}

async function cancelReservation(reservationId) {
    if (confirm('确定要取消这个预约吗？')) {
        try {
            await fetch(`${API_BASE}/reservations/${reservationId}`, {
                method: 'DELETE'
            });
            loadReservations();
        } catch (e) {
            console.error('取消预约失败:', e);
        }
    }
}

async function showMemberDetail(memberId) {
    try {
        const res = await fetch(`${API_BASE}/members/${memberId}`);
        const data = await res.json();
        const member = data.member;
        const history = data.history;
        
        document.getElementById('memberDetailInfo').innerHTML = `
            <p><strong>姓名:</strong> ${member.name}</p>
            <p><strong>手机号:</strong> ${member.phone}</p>
            <p><strong>等级:</strong> ${member.level}</p>
            <p><strong>余额:</strong> ¥${member.balance}</p>
            <p><strong>积分:</strong> ${member.points}</p>
            <p><strong>有效期:</strong> ${member.expiry_date || '无'}</p>
            <p><strong>注册时间:</strong> ${formatDateTime(member.created_at)}</p>
        `;
        
        document.getElementById('memberHistory').innerHTML = `
            <h4 style="margin-bottom:15px">积分流水</h4>
            ${history.map(h => `
                <div class="history-item">
                    <span class="history-type ${h.type}">${h.type}</span>
                    <span>${h.amount} 积分</span>
                    <span>${formatDateTime(h.created_at)}</span>
                </div>
            `).join('')}
        `;
        
        document.getElementById('memberDetailModal').classList.add('active');
    } catch (e) {
        console.error('获取会员详情失败:', e);
    }
}

document.querySelectorAll('.modal').forEach(modal => {
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.classList.remove('active');
        }
    });
});
