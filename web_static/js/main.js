// 全局变量
let currentPage = 1;
let allReports = [];
let filteredReports = [];
const reportsPerPage = 10;

// DOM 加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

// 初始化应用
function initializeApp() {
    // 获取报告数据
    if (typeof window.reportsData !== 'undefined') {
        allReports = window.reportsData;
        filteredReports = [...allReports];
    }
    
    // 初始化事件监听器
    initializeEventListeners();
    
    // 初始化页面
    if (document.getElementById('reportsList')) {
        sortReports();
        displayReports();
    }
    
    // 初始化实时时钟
    initializeClock();
    
    // 初始化工具提示
    initializeTooltips();
    
    // 初始化键盘快捷键
    initializeKeyboardShortcuts();
}

// 初始化事件监听器
function initializeEventListeners() {
    // 搜索功能
    const searchInput = document.getElementById('searchInput');
    if (searchInput) {
        searchInput.addEventListener('input', debounce(function(e) {
            filterReports();
        }, 300));
    }
    
    // 严重程度筛选
    const severityFilter = document.getElementById('severityFilter');
    if (severityFilter) {
        severityFilter.addEventListener('change', function(e) {
            filterReports();
        });
    }
    
    // 排序
    const sortOrder = document.getElementById('sortOrder');
    if (sortOrder) {
        sortOrder.addEventListener('change', function(e) {
            sortReports();
        });
    }
    
    // 自动刷新切换
    const autoRefreshToggle = document.getElementById('autoRefreshToggle');
    if (autoRefreshToggle) {
        autoRefreshToggle.addEventListener('change', function(e) {
            toggleAutoRefresh(e.target.checked);
        });
    }
}

// 防抖函数
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// 查看报告详情
function viewReport(filename) {
    window.open(`/report/${filename}`, '_blank');
}

// 筛选报告
function filterReports() {
    const searchTerm = document.getElementById('searchInput')?.value.toLowerCase() || '';
    const severityFilter = document.getElementById('severityFilter')?.value || '';
    
    filteredReports = allReports.filter(report => {
        const matchesSearch = !searchTerm || 
            report.summary.toLowerCase().includes(searchTerm) ||
            report.filename.toLowerCase().includes(searchTerm);
        
        const matchesSeverity = !severityFilter || report.severity === severityFilter;
        
        return matchesSearch && matchesSeverity;
    });
    
    currentPage = 1; // 重置页码
    sortReports();
    displayReports();
    updateStatistics();
}

// 排序报告
function sortReports() {
    const sortOrder = document.getElementById('sortOrder')?.value || 'newest';
    
    filteredReports.sort((a, b) => {
        switch(sortOrder) {
            case 'oldest':
                return new Date(a.timestamp) - new Date(b.timestamp);
            case 'severity':
                const severityOrder = { 'critical': 4, 'high': 3, 'medium': 2, 'normal': 1 };
                return (severityOrder[b.severity] || 0) - (severityOrder[a.severity] || 0);
            case 'newest':
            default:
                return new Date(b.timestamp) - new Date(a.timestamp);
        }
    });
    
    displayReports();
}

// 显示报告
function displayReports() {
    const reportsList = document.getElementById('reportsList');
    if (!reportsList) return;
    
    const displayCount = currentPage * reportsPerPage;
    const reportsToShow = filteredReports.slice(0, displayCount);
    
    if (reportsToShow.length === 0) {
        reportsList.innerHTML = `
            <div class="empty-state fade-in-up">
                <i class="fas fa-search"></i>
                <h4>未找到匹配的报告</h4>
                <p>请尝试调整搜索条件或筛选器。</p>
                <button class="btn btn-primary" onclick="clearFilters()">
                    <i class="fas fa-times me-2"></i>清除筛选
                </button>
            </div>
        `;
        return;
    }
    
    let html = '';
    reportsToShow.forEach((report, index) => {
        const severityClass = getSeverityClass(report.severity);
        const severityText = getSeverityText(report.severity);
        const severityIcon = getSeverityIcon(report.severity);
        
        const reportDate = new Date(report.timestamp);
        const formattedTime = formatDateTime(reportDate);
        const shortTime = formatShortTime(reportDate);
        
        html += `
            <div class="report-item severity-${severityClass} fade-in-up" 
                 data-severity="${report.severity}" 
                 data-filename="${report.filename}"
                 style="animation-delay: ${index * 0.1}s">
                <div class="report-header">
                    <h5 class="report-title">
                        <i class="fas fa-${severityIcon} me-2"></i>
                        巡检报告 - ${formattedTime}
                    </h5>
                    <span class="report-time">
                        <i class="fas fa-clock me-1"></i>
                        ${shortTime}
                    </span>
                </div>
                
                <div class="report-summary">
                    ${truncateText(report.summary, 100)}
                </div>
                
                <div class="report-meta">
                    <div class="d-flex gap-2 align-items-center">
                        <span class="severity-badge severity-${severityClass}">
                            ${severityText}
                        </span>
                        <span class="anomaly-count">
                            <i class="fas fa-bug me-1"></i>
                            ${report.anomaly_count} 个异常
                        </span>
                    </div>
                    
                    <div class="d-flex gap-2">
                        <button class="btn btn-primary btn-sm" onclick="viewReport('${report.filename}')" 
                                title="查看详细报告">
                            <i class="fas fa-eye me-1"></i>查看详情
                        </button>
                        <button class="btn btn-outline-secondary btn-sm" onclick="shareReport('${report.filename}')"
                                title="分享报告">
                            <i class="fas fa-share-alt"></i>
                        </button>
                    </div>
                </div>
            </div>
        `;
    });
    
    // 显示加载更多按钮
    if (filteredReports.length > displayCount) {
        html += `
            <button class="load-more-btn" onclick="loadMoreReports()">
                <i class="fas fa-chevron-down me-2"></i>
                加载更多报告 (还有 ${filteredReports.length - displayCount} 个)
            </button>
        `;
    }
    
    reportsList.innerHTML = html;
}

// 加载更多报告
function loadMoreReports() {
    currentPage++;
    displayReports();
}

// 刷新报告
function refreshReports() {
    showLoading('正在刷新报告...');
    setTimeout(() => {
        location.reload();
    }, 1000);
}

// 导出报告
function exportReports() {
    const data = filteredReports.map(report => ({
        filename: report.filename,
        timestamp: report.timestamp,
        severity: report.severity,
        anomaly_count: report.anomaly_count,
        summary: report.summary
    }));
    
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `patrol_reports_${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    
    showNotification('报告导出成功', 'success');
}

// 分享报告
function shareReport(filename) {
    const url = `${window.location.origin}/report/${filename}`;
    
    if (navigator.share) {
        navigator.share({
            title: '巡检报告',
            text: '查看系统巡检报告',
            url: url
        });
    } else {
        // 复制到剪贴板
        navigator.clipboard.writeText(url).then(() => {
            showNotification('报告链接已复制到剪贴板', 'success');
        }).catch(() => {
            // 降级方案
            const textArea = document.createElement('textarea');
            textArea.value = url;
            document.body.appendChild(textArea);
            textArea.select();
            document.execCommand('copy');
            document.body.removeChild(textArea);
            showNotification('报告链接已复制到剪贴板', 'success');
        });
    }
}

// 清除筛选
function clearFilters() {
    document.getElementById('searchInput').value = '';
    document.getElementById('severityFilter').value = '';
    document.getElementById('sortOrder').value = 'newest';
    
    filteredReports = [...allReports];
    currentPage = 1;
    sortReports();
    displayReports();
    updateStatistics();
}

// 更新统计信息
function updateStatistics() {
    const totalElement = document.querySelector('.stat-total .stat-number');
    const normalElement = document.querySelector('.stat-normal .stat-number');
    const warningElement = document.querySelector('.stat-warning .stat-number');
    const criticalElement = document.querySelector('.stat-critical .stat-number');
    
    if (totalElement) {
        const total = filteredReports.length;
        const normal = filteredReports.filter(r => r.severity === 'normal').length;
        const warning = filteredReports.filter(r => ['medium', 'high'].includes(r.severity)).length;
        const critical = filteredReports.filter(r => r.severity === 'critical').length;
        
        animateNumber(totalElement, total);
        animateNumber(normalElement, normal);
        animateNumber(warningElement, warning);
        animateNumber(criticalElement, critical);
    }
}

// 数字动画
function animateNumber(element, targetNumber) {
    const startNumber = parseInt(element.textContent) || 0;
    const duration = 1000;
    const startTime = Date.now();
    
    function update() {
        const elapsed = Date.now() - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const currentNumber = Math.floor(startNumber + (targetNumber - startNumber) * progress);
        
        element.textContent = currentNumber;
        
        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }
    
    update();
}

// 工具函数
function getSeverityClass(severity) {
    if (severity === 'normal') return 'normal';
    if (['medium', 'high'].includes(severity)) return 'warning';
    return 'danger';
}

function getSeverityText(severity) {
    if (severity === 'normal') return '正常';
    if (['medium', 'high'].includes(severity)) return '警告';
    return '严重';
}

function getSeverityIcon(severity) {
    if (severity === 'normal') return 'check-circle';
    if (['medium', 'high'].includes(severity)) return 'exclamation-triangle';
    return 'times-circle';
}

function formatDateTime(date) {
    return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function formatShortTime(date) {
    return date.toLocaleString('zh-CN', {
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function truncateText(text, maxLength) {
    if (text.length <= maxLength) return text;
    return text.substring(0, maxLength) + '...';
}

// 显示通知
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} notification`;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 9999;
        min-width: 300px;
        animation: slideInRight 0.3s ease-out;
    `;
    notification.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check' : type === 'error' ? 'times' : 'info'}-circle me-2"></i>
        ${message}
        <button type="button" class="btn-close" onclick="this.parentElement.remove()"></button>
    `;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 5000);
}

// 显示加载状态
function showLoading(message = '加载中...') {
    const loading = document.createElement('div');
    loading.id = 'loadingOverlay';
    loading.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0, 0, 0, 0.5);
        display: flex;
        justify-content: center;
        align-items: center;
        z-index: 9999;
    `;
    loading.innerHTML = `
        <div class="text-center text-white">
            <div class="loading-spinner mb-3"></div>
            <div>${message}</div>
        </div>
    `;
    
    document.body.appendChild(loading);
}

// 隐藏加载状态
function hideLoading() {
    const loading = document.getElementById('loadingOverlay');
    if (loading) {
        loading.remove();
    }
}

// 初始化实时时钟
function initializeClock() {
    const clockElement = document.getElementById('currentTime');
    if (clockElement) {
        function updateClock() {
            const now = new Date();
            clockElement.textContent = now.toLocaleString('zh-CN', {
                year: 'numeric',
                month: '2-digit',
                day: '2-digit',
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit'
            });
        }
        
        updateClock();
        setInterval(updateClock, 1000);
    }
}

// 初始化工具提示
function initializeTooltips() {
    if (typeof bootstrap !== 'undefined') {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[title]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }
}

// 初始化键盘快捷键
function initializeKeyboardShortcuts() {
    document.addEventListener('keydown', function(e) {
        if (e.ctrlKey || e.metaKey) {
            switch(e.key) {
                case 'f':
                    e.preventDefault();
                    const searchInput = document.getElementById('searchInput');
                    if (searchInput) {
                        searchInput.focus();
                        searchInput.select();
                    }
                    break;
                case 'r':
                    e.preventDefault();
                    refreshReports();
                    break;
                case 'e':
                    e.preventDefault();
                    exportReports();
                    break;
            }
        }
        
        // ESC 键清除筛选
        if (e.key === 'Escape') {
            clearFilters();
        }
    });
}

// 自动刷新功能
let autoRefreshInterval;

function toggleAutoRefresh(enabled) {
    if (enabled) {
        autoRefreshInterval = setInterval(() => {
            refreshReports();
        }, 30000); // 30秒刷新一次
        showNotification('已启用自动刷新 (30秒)', 'success');
    } else {
        if (autoRefreshInterval) {
            clearInterval(autoRefreshInterval);
            autoRefreshInterval = null;
        }
        showNotification('已关闭自动刷新', 'info');
    }
}

// 添加CSS动画
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    .notification {
        animation: slideInRight 0.3s ease-out;
    }
    
    .btn-close {
        background: none;
        border: none;
        font-size: 1.2rem;
        opacity: 0.7;
        cursor: pointer;
        margin-left: auto;
    }
    
    .btn-close:hover {
        opacity: 1;
    }
`;
document.head.appendChild(style);