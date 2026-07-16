document.addEventListener('DOMContentLoaded', function() {
    const logoutForm = document.getElementById('logoutForm');
    const confirmToast = document.getElementById('logout-confirm-toast');
    const loadingToast = document.getElementById('logout-overlay');
    const confirmYesBtn = document.getElementById('confirmLogoutYes');
    const confirmNoBtn = document.getElementById('confirmLogoutNo');

    if (logoutForm && confirmToast && loadingToast && confirmYesBtn && confirmNoBtn) {
        logoutForm.addEventListener('submit', function(e) {
            e.preventDefault();
            confirmToast.style.display = 'flex';
        });

        confirmNoBtn.addEventListener('click', function() {
            confirmToast.style.display = 'none';
        });

        confirmYesBtn.addEventListener('click', function() {
            confirmToast.style.display = 'none';
            loadingToast.style.display = 'flex';
            
            setTimeout(() => {
                logoutForm.submit();
            }, 1200);
        });

        // Efeito visual nos botões
        [confirmYesBtn, confirmNoBtn].forEach(btn => {
            btn.addEventListener('mouseover', () => btn.style.opacity = '0.8');
            btn.addEventListener('mouseout', () => btn.style.opacity = '1');
        });
    }
});
