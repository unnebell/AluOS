document.addEventListener('DOMContentLoaded', () => {
    const sidebar = document.getElementById('sidebar');
    const menuToggle = document.getElementById('menuToggle');
    const toggleIcon = document.getElementById('toggleIcon');
    const body = document.body;

    const mode = localStorage.getItem('sidebar-mode') || 'mobile';
    if (mode === 'fixed' && sidebar) {
        sidebar.classList.add('expanded');
        body.classList.add('sidebar-expanded-body');
        if (menuToggle) menuToggle.style.display = 'none';
    }

    if (menuToggle && sidebar && toggleIcon) {
        menuToggle.addEventListener('click', () => {
            if (localStorage.getItem('sidebar-mode') === 'fixed') return;
            const isExpanded = sidebar.classList.toggle('expanded');
            body.classList.toggle('sidebar-expanded-body');
            menuToggle.setAttribute('aria-expanded', isExpanded);
            
            // Alterna ícones de menu / fechar
            if (isExpanded) {
                toggleIcon.className = 'bi bi-x-lg';
            } else {
                toggleIcon.className = 'bi bi-list';
            }
        });
    }
});
