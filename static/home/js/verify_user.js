// Verify User Page JavaScript

(function() {
    'use strict';

    // DOM Content Loaded
    document.addEventListener('DOMContentLoaded', function() {
        initializeVerifyUserPage();
    });

    // Initialize page
    function initializeVerifyUserPage() {
        setupSearchFilter();
        setupStatusFilter();
        setupActionButtons();
        setupImagePreview();
        setupTableSorting();
        addRowAnimations();
    }

    // Search functionality
    function setupSearchFilter() {
        const searchInput = document.getElementById('searchInput');
        if (!searchInput) return;

        searchInput.addEventListener('input', function(e) {
            const searchTerm = e.target.value.toLowerCase();
            filterTable(searchTerm);
        });
    }

    // Filter table rows
    function filterTable(searchTerm) {
        const tableRows = document.querySelectorAll('.verify-user-table tbody tr');

        tableRows.forEach(row => {
            const text = row.textContent.toLowerCase();
            if (text.includes(searchTerm)) {
                row.style.display = '';
                row.classList.add('fade-in');
            } else {
                row.style.display = 'none';
            }
        });

        updateEmptyState();
    }

    // Status filter
    function setupStatusFilter() {
        const statusFilter = document.getElementById('statusFilter');
        if (!statusFilter) return;

        statusFilter.addEventListener('change', function(e) {
            const selectedStatus = e.target.value.toLowerCase();
            const tableRows = document.querySelectorAll('.verify-user-table tbody tr');

            tableRows.forEach(row => {
                const status = row.querySelector('.status-badge')?.textContent.toLowerCase() || '';

                if (selectedStatus === 'all' || status.includes(selectedStatus)) {
                    row.style.display = '';
                } else {
                    row.style.display = 'none';
                }
            });

            updateEmptyState();
        });
    }

    // Update empty state message
    function updateEmptyState() {
        const tableBody = document.querySelector('.verify-user-table tbody');
        const visibleRows = Array.from(tableBody.querySelectorAll('tr')).filter(
            row => row.style.display !== 'none'
        );

        const emptyState = document.getElementById('emptyState');
        if (visibleRows.length === 0) {
            if (!emptyState) {
                const emptyRow = document.createElement('tr');
                emptyRow.id = 'emptyState';
                emptyRow.innerHTML = `
                    <td colspan="7" class="empty-state">
                        <i class="fa fa-users fa-3x"></i>
                        <h5>No users found</h5>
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

    // Action buttons with confirmation
    function setupActionButtons() {
        // Accept buttons
        document.querySelectorAll('.btn-accept').forEach(btn => {
            btn.addEventListener('click', function(e) {
                e.preventDefault();
                const userName = this.closest('tr').querySelector('td:nth-child(2)').textContent;

                if (confirm(`Are you sure you want to accept user: ${userName}?`)) {
                    showLoading();
                    window.location.href = this.href;
                }
            });
        });

        // Reject buttons
        document.querySelectorAll('.btn-reject').forEach(btn => {
            btn.addEventListener('click', function(e) {
                e.preventDefault();
                const userName = this.closest('tr').querySelector('td:nth-child(2)').textContent;

                if (confirm(`Are you sure you want to reject user: ${userName}?`)) {
                    showLoading();
                    window.location.href = this.href;
                }
            });
        });
    }

    // Image preview modal
    function setupImagePreview() {
        document.querySelectorAll('.user-photo').forEach(img => {
            img.addEventListener('click', function() {
                showImageModal(this.src, this.alt);
            });
        });
    }

    // Show image in modal
    function showImageModal(src, alt) {
        const modal = document.createElement('div');
        modal.className = 'image-modal';
        modal.innerHTML = `
            <div class="modal-overlay" onclick="this.parentElement.remove()">
                <div class="modal-content" onclick="event.stopPropagation()">
                    <span class="close-modal" onclick="this.closest('.image-modal').remove()">&times;</span>
                    <img src="${src}" alt="${alt}" style="max-width: 90%; max-height: 90vh; border-radius: 8px;">
                </div>
            </div>
        `;
        document.body.appendChild(modal);

        // Add modal styles
        const style = document.createElement('style');
        style.textContent = `
            .image-modal {
                position: fixed;
                top: 0;
                left: 0;
                right: 0;
                bottom: 0;
                z-index: 10000;
            }
            .modal-overlay {
                width: 100%;
                height: 100%;
                background: rgba(0, 0, 0, 0.9);
                display: flex;
                align-items: center;
                justify-content: center;
                cursor: pointer;
            }
            .modal-content {
                position: relative;
                cursor: default;
            }
            .close-modal {
                position: absolute;
                top: -40px;
                right: 0;
                color: white;
                font-size: 40px;
                cursor: pointer;
                transition: transform 0.3s;
            }
            .close-modal:hover {
                transform: scale(1.2);
            }
        `;
        document.head.appendChild(style);
    }

    // Table sorting
    function setupTableSorting() {
        const headers = document.querySelectorAll('.verify-user-table thead th');

        headers.forEach((header, index) => {
            if (index === 4 || index === 6) return; // Skip Photo and Actions columns

            header.style.cursor = 'pointer';
            header.title = 'Click to sort';

            header.addEventListener('click', function() {
                sortTable(index);
            });
        });
    }

    // Sort table by column
    function sortTable(columnIndex) {
        const table = document.querySelector('.verify-user-table');
        const tbody = table.querySelector('tbody');
        const rows = Array.from(tbody.querySelectorAll('tr'));

        const isAscending = table.dataset.sortOrder !== 'asc';
        table.dataset.sortOrder = isAscending ? 'asc' : 'desc';

        rows.sort((a, b) => {
            const aText = a.cells[columnIndex].textContent.trim();
            const bText = b.cells[columnIndex].textContent.trim();

            return isAscending
                ? aText.localeCompare(bText)
                : bText.localeCompare(aText);
        });

        rows.forEach(row => tbody.appendChild(row));

        // Visual feedback
        showToast('Table sorted', 'success');
    }

    // Add row animations
    function addRowAnimations() {
        const rows = document.querySelectorAll('.verify-user-table tbody tr');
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

    // Hide loading overlay
    function hideLoading() {
        const loading = document.querySelector('.loading-overlay');
        if (loading) {
            loading.remove();
        }
    }

    // Show toast notification
    function showToast(message, type = 'success') {
        const toast = document.createElement('div');
        toast.className = `toast-notification ${type}`;
        toast.innerHTML = `
            <i class="fa fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'} me-2"></i>
            ${message}
        `;
        document.body.appendChild(toast);

        setTimeout(() => {
            toast.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    // Export count functionality
    window.updateUserCount = function() {
        const tableRows = document.querySelectorAll('.verify-user-table tbody tr');
        const pendingCount = Array.from(tableRows).filter(row =>
            row.querySelector('.status-pending')
        ).length;

        const countBadge = document.querySelector('.verify-user-header .badge');
        if (countBadge) {
            countBadge.textContent = `${pendingCount} Pending`;
        }
    };

    // Initialize count
    if (typeof updateUserCount === 'function') {
        updateUserCount();
    }

    // Refresh button functionality
    const refreshBtn = document.getElementById('refreshBtn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', function() {
            showLoading();
            location.reload();
        });
    }

    // Print functionality
    window.printTable = function() {
        window.print();
    };

    // Export to CSV functionality
    window.exportToCSV = function() {
        const table = document.querySelector('.verify-user-table');
        const rows = table.querySelectorAll('tr');
        let csv = [];

        rows.forEach(row => {
            const cols = row.querySelectorAll('td, th');
            const rowData = Array.from(cols).map(col => {
                // Skip image column
                if (col.querySelector('img')) return 'Photo';
                // Skip action buttons
                if (col.querySelector('.action-buttons')) return 'Actions';
                return col.textContent.trim();
            });
            csv.push(rowData.join(','));
        });

        const csvContent = csv.join('\n');
        const blob = new Blob([csvContent], { type: 'text/csv' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `user_verification_${new Date().toISOString().split('T')[0]}.csv`;
        a.click();
        window.URL.revokeObjectURL(url);

        showToast('Data exported successfully', 'success');
    };

})();/**
 * Created by reach on 26-Nov-25.
 */
