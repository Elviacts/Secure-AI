// Feedback Admin Page JavaScript

(function() {
    'use strict';

    // DOM Content Loaded
    document.addEventListener('DOMContentLoaded', function() {
        initializeFeedbackPage();
    });

    // Window load - ensure everything is ready
    window.addEventListener('load', function() {
        // Calculate statistics after full page load
        calculateStatistics();
    });

    // Initialize page
    function initializeFeedbackPage() {
        setupSearchFilter();
        setupStarFilter();
        setupHelpfulnessFilter();
        setupActionButtons();
        setupFeedbackExpand();
        addRowAnimations();
        setupTableSorting();
    }

    // Search functionality
    function setupSearchFilter() {
        const searchInput = document.getElementById('searchInput');
        if (!searchInput) return;

        searchInput.addEventListener('input', function(e) {
            const searchTerm = e.target.value.toLowerCase();
            filterTable();
        });
    }

    // Star rating filter
    function setupStarFilter() {
        const starFilter = document.getElementById('starFilter');
        if (!starFilter) return;

        starFilter.addEventListener('change', function() {
            filterTable();
        });
    }

    // Helpfulness filter
    function setupHelpfulnessFilter() {
        const helpfulnessFilter = document.getElementById('helpfulnessFilter');
        if (!helpfulnessFilter) return;

        helpfulnessFilter.addEventListener('change', function() {
            filterTable();
        });
    }

    // Combined filter function
    function filterTable() {
        const searchTerm = document.getElementById('searchInput')?.value.toLowerCase() || '';
        const starFilter = document.getElementById('starFilter')?.value || 'all';
        const helpfulnessFilter = document.getElementById('helpfulnessFilter')?.value || 'all';

        const tableRows = document.querySelectorAll('.feedback-table tbody tr');

        tableRows.forEach(row => {
            const text = row.textContent.toLowerCase();
            const stars = row.dataset.stars || '';
            const helpfulness = row.dataset.helpfulness?.toLowerCase() || '';

            const matchesSearch = text.includes(searchTerm);
            const matchesStar = starFilter === 'all' || stars === starFilter;
            const matchesHelpfulness = helpfulnessFilter === 'all' || 
                (helpfulnessFilter === 'yes' && (helpfulness.includes('yes') || helpfulness.includes('helpful'))) ||
                (helpfulnessFilter === 'no' && (helpfulness.includes('no') || helpfulness.includes('not'))) ||
                (helpfulnessFilter === 'neutral' && !(helpfulness.includes('yes') || helpfulness.includes('no') || helpfulness.includes('helpful') || helpfulness.includes('not')));

            if (matchesSearch && matchesStar && matchesHelpfulness) {
                row.style.display = '';
                row.classList.add('fade-in');
            } else {
                row.style.display = 'none';
            }
        });

        updateEmptyState();
        updateFilteredCount();
    }

    // Update empty state
    function updateEmptyState() {
        const tableBody = document.querySelector('.feedback-table tbody');
        const visibleRows = Array.from(tableBody.querySelectorAll('tr')).filter(
            row => row.style.display !== 'none' && !row.id.includes('emptyState')
        );

        const emptyState = document.getElementById('emptyStateFeedback');
        if (visibleRows.length === 0) {
            if (!emptyState) {
                const emptyRow = document.createElement('tr');
                emptyRow.id = 'emptyStateFeedback';
                emptyRow.innerHTML = `
                    <td colspan="8" class="empty-state-feedback">
                        <i class="fa fa-comments fa-3x"></i>
                        <h5>No feedback found</h5>
                        <p>Try adjusting your search or filter criteria</p>
                    </td>
                `;
                tableBody.appendChild(emptyRow);
            }
        } else {
            if (emptyState) {
                emptyState.remove();
            }
        }
    }

    // Update filtered count
    function updateFilteredCount() {
        const visibleRows = Array.from(document.querySelectorAll('.feedback-table tbody tr')).filter(
            row => row.style.display !== 'none' && !row.id.includes('emptyState')
        );

        const countBadge = document.getElementById('filteredCount');
        if (countBadge) {
            // Preserve the icon and update only the count text
            const icon = countBadge.querySelector('i');
            if (icon) {
                countBadge.innerHTML = `<i class="fa fa-filter"></i> ${visibleRows.length} Showing`;
            } else {
                countBadge.textContent = `${visibleRows.length} Showing`;
            }
        }
    }

    // Action buttons
    function setupActionButtons() {
        // View Detail buttons
        document.querySelectorAll('.btn-view-feedback').forEach(btn => {
            btn.addEventListener('click', function(e) {
                e.preventDefault();
                const row = this.closest('tr');
                showFeedbackDetail(row);
            });
        });

        // Mark as Reviewed buttons
        document.querySelectorAll('.btn-mark-reviewed').forEach(btn => {
            btn.addEventListener('click', function(e) {
                e.preventDefault();
                const username = this.closest('tr').querySelector('td:nth-child(2)').textContent;

                if (confirm(`Mark feedback from ${username} as reviewed?`)) {
                    showLoading();
                    window.location.href = this.href;
                }
            });
        });

        // Archive buttons
        document.querySelectorAll('.btn-archive-feedback').forEach(btn => {
            btn.addEventListener('click', function(e) {
                e.preventDefault();
                const username = this.closest('tr').querySelector('td:nth-child(2)').textContent;

                if (confirm(`Archive feedback from ${username}?`)) {
                    showLoading();
                    window.location.href = this.href;
                }
            });
        });

        // Delete buttons
        document.querySelectorAll('.btn-delete-feedback').forEach(btn => {
            btn.addEventListener('click', function(e) {
                e.preventDefault();
                const username = this.closest('tr').querySelector('td:nth-child(2)').textContent;

                if (confirm(`Are you sure you want to delete feedback from ${username}? This action cannot be undone.`)) {
                    showLoading();
                    window.location.href = this.href;
                }
            });
        });
    }

    // Show feedback detail modal
    function showFeedbackDetail(row) {
        const id = row.querySelector('td:nth-child(1)').textContent;
        const username = row.querySelector('td:nth-child(2)').textContent;
        const stars = row.dataset.stars || '0';
        const helpfulness = row.dataset.helpfulness || 'N/A';
        const information = row.dataset.information || 'N/A';
        const subject = row.dataset.subject || 'N/A';
        const status = row.querySelector('.status-badge-feedback')?.textContent || 'N/A';

        const modal = document.createElement('div');
        modal.className = 'feedback-modal';
        modal.innerHTML = `
            <div class="feedback-modal-content">
                <div class="feedback-modal-header">
                    <h5><i class="fa fa-comment-dots me-2"></i>Feedback Details</h5>
                    <button class="close-modal-feedback">&times;</button>
                </div>
                <div class="feedback-modal-body">
                    <div class="feedback-detail-row">
                        <span class="feedback-detail-label">ID:</span>
                        <span class="feedback-detail-value">${id}</span>
                    </div>
                    <div class="feedback-detail-row">
                        <span class="feedback-detail-label">Username:</span>
                        <span class="feedback-detail-value">${username}</span>
                    </div>
                    <div class="feedback-detail-row">
                        <span class="feedback-detail-label">Rating:</span>
                        <div class="feedback-detail-value">
                            ${generateStarRating(parseInt(stars))}
                            <span class="rating-number">${stars}/5</span>
                        </div>
                    </div>
                    <div class="feedback-detail-row">
                        <span class="feedback-detail-label">Was this helpful?</span>
                        <span class="feedback-detail-value">${helpfulness}</span>
                    </div>
                    <div class="feedback-detail-row">
                        <span class="feedback-detail-label">Subject:</span>
                        <span class="feedback-detail-value">${subject}</span>
                    </div>
                    <div class="feedback-detail-row">
                        <span class="feedback-detail-label">Feedback:</span>
                        <div class="feedback-detail-value" style="margin-top: 0.5rem;">${information}</div>
                    </div>
                    <div class="feedback-detail-row">
                        <span class="feedback-detail-label">Status:</span>
                        <span class="feedback-detail-value">${status}</span>
                    </div>
                </div>
            </div>
        `;

        document.body.appendChild(modal);

        // Close modal handlers
        modal.querySelector('.close-modal-feedback').addEventListener('click', function() {
            modal.remove();
        });

        modal.querySelector('.feedback-modal').addEventListener('click', function(e) {
            if (e.target === this) {
                modal.remove();
            }
        });
    }

    // Generate star rating HTML
    function generateStarRating(stars) {
        let html = '<div class="star-rating">';
        for (let i = 1; i <= 5; i++) {
            if (i <= stars) {
                html += '<i class="fa fa-star"></i>';
            } else {
                html += '<i class="fa fa-star empty"></i>';
            }
        }
        html += '</div>';
        return html;
    }

    // Expand/collapse feedback information
    function setupFeedbackExpand() {
        document.querySelectorAll('.feedback-info').forEach(info => {
            info.addEventListener('click', function() {
                const fullText = this.dataset.fulltext;
                if (fullText) {
                    showToast('Click "View Detail" to see full feedback', 'info');
                }
            });
        });
    }

    // Calculate and display statistics
    function calculateStatistics() {
        // Try different selectors to find table rows
        let rows = document.querySelectorAll('.feedback-table tbody tr');
        
        if (rows.length === 0) {
            rows = document.querySelectorAll('table.feedback-table tbody tr');
        }
        
        if (rows.length === 0) {
            rows = document.querySelectorAll('tr[data-stars]');
        }

        console.log('calculateStatistics: Found', rows.length, 'rows');

        let totalFeedback = rows.length;
        let totalStars = 0;

        rows.forEach((row, index) => {
            const stars = parseInt(row.dataset.stars) || 0;
            console.log(`Row ${index}: data-stars="${row.dataset.stars}", parsed=${stars}`);
            totalStars += stars;
        });

        const averageRating = totalFeedback > 0 ? (totalStars / totalFeedback).toFixed(1) : 0;
        console.log(`Statistics: total=${totalFeedback}, totalStars=${totalStars}, average=${averageRating}`);

        // Update statistics display
        const totalEl = document.getElementById('totalFeedbackStat');
        const avgEl = document.getElementById('averageRatingStat');
        
        if (totalEl) {
            totalEl.textContent = totalFeedback;
            console.log('Updated totalFeedbackStat to', totalFeedback);
        } else {
            console.log('totalFeedbackStat element not found');
        }
        
        if (avgEl) {
            avgEl.textContent = averageRating;
            console.log('Updated averageRatingStat to', averageRating);
        } else {
            console.log('averageRatingStat element not found');
        }
        
        document.getElementById('pendingFeedbackStat')?.textContent = 'N/A';
        document.getElementById('reviewedFeedbackStat')?.textContent = totalFeedback;
    }

    // Table sorting
    function setupTableSorting() {
        const headers = document.querySelectorAll('.feedback-table thead th');

        headers.forEach((header, index) => {
            if (index === 7) return; // Skip Actions column

            header.style.cursor = 'pointer';
            header.title = 'Click to sort';

            header.addEventListener('click', function() {
                sortTable(index);
            });
        });
    }

    // Sort table by column
    function sortTable(columnIndex) {
        const table = document.querySelector('.feedback-table');
        const tbody = table.querySelector('tbody');
        const rows = Array.from(tbody.querySelectorAll('tr:not(#emptyStateFeedback)'));

        const isAscending = table.dataset.sortOrder !== 'asc';
        table.dataset.sortOrder = isAscending ? 'asc' : 'desc';

        rows.sort((a, b) => {
            let aText, bText;

            // Special handling for star rating column
            if (columnIndex === 2) {
                aText = a.dataset.stars || '0';
                bText = b.dataset.stars || '0';
                return isAscending ? aText - bText : bText - aText;
            } else {
                aText = a.cells[columnIndex].textContent.trim();
                bText = b.cells[columnIndex].textContent.trim();
                return isAscending
                    ? aText.localeCompare(bText)
                    : bText.localeCompare(aText);
            }
        });

        rows.forEach(row => tbody.appendChild(row));
        showToast('Table sorted', 'success');
    }

    // Add row animations
    function addRowAnimations() {
        const rows = document.querySelectorAll('.feedback-table tbody tr');
        rows.forEach((row, index) => {
            row.style.opacity = '0';
            row.style.transform = 'translateX(-20px)';

            setTimeout(() => {
                row.style.transition = 'all 0.3s ease';
                row.style.opacity = '1';
                row.style.transform = 'translateX(0)';
            }, index * 50);
        });
    }

    // Show loading overlay
    function showLoading() {
        const loading = document.createElement('div');
        loading.className = 'loading-overlay';
        loading.innerHTML = '<div class="loading-spinner"></div>';
        document.body.appendChild(loading);
    }

    // Show toast notification
    function showToast(message, type = 'success') {
        const toast = document.createElement('div');
        toast.className = `toast-notification ${type}`;
        const icon = type === 'success' ? 'check-circle' :
                     type === 'error' ? 'exclamation-circle' : 'info-circle';
        toast.innerHTML = `
            <i class="fa fa-${icon} me-2"></i>
            ${message}
        `;
        document.body.appendChild(toast);

        setTimeout(() => {
            toast.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    // Export to CSV
    window.exportFeedbackToCSV = function() {
        const table = document.querySelector('.feedback-table');
        const rows = table.querySelectorAll('tr');
        let csv = [];

        rows.forEach((row, index) => {
            if (row.id === 'emptyStateFeedback') return;

            const cols = row.querySelectorAll('td, th');
            const rowData = Array.from(cols).map((col, colIndex) => {
                if (colIndex === 7) return ''; // Skip actions
                if (col.querySelector('.star-rating')) {
                    return row.dataset.stars || '0';
                }
                return col.textContent.trim().replace(/,/g, ';');
            });
            csv.push(rowData.join(','));
        });

        const csvContent = csv.join('\n');
        const blob = new Blob([csvContent], { type: 'text/csv' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `feedback_data_${new Date().toISOString().split('T')[0]}.csv`;
        a.click();
        window.URL.revokeObjectURL(url);

        showToast('Feedback data exported successfully', 'success');
    };

    // Print function
    window.printFeedback = function() {
        window.print();
    };

    // Refresh button
    const refreshBtn = document.getElementById('refreshBtnFeedback');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', function() {
            showLoading();
            location.reload();
        });
    }

})();