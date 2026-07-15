document.addEventListener('DOMContentLoaded', () => {
    const sidebar = document.getElementById('sidebar');
    const menuToggle = document.getElementById('menuToggle');
    const toggleIcon = document.getElementById('toggleIcon');
    const body = document.body;

    if (menuToggle && sidebar && toggleIcon) {
        menuToggle.addEventListener('click', () => {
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
