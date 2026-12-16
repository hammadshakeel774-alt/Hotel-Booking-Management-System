
document.addEventListener("DOMContentLoaded", function () {

    // Confirm JavaScript is loaded
    console.log("Hotel Management System JavaScript Loaded");

    // Automatically close alert messages
    const alerts = document.querySelectorAll(".alert");

    alerts.forEach(function (alert) {
        setTimeout(function () {
            alert.style.display = "none";
        }, 5000);
    });

    // Confirm delete actions
    const deleteButtons = document.querySelectorAll(
        ".delete-btn, [data-confirm]"
    );

    deleteButtons.forEach(function (button) {
        button.addEventListener("click", function (event) {
            const message = button.getAttribute("data-confirm")
                || "Are you sure you want to delete this record?";

            if (!confirm(message)) {
                event.preventDefault();
            }
        });
    });

    // Automatically calculate booking nights
    const checkIn = document.querySelector("#check_in");
    const checkOut = document.querySelector("#check_out");

    function calculateNights() {
        if (!checkIn || !checkOut) return;

        const start = new Date(checkIn.value);
        const end = new Date(checkOut.value);

        if (!checkIn.value || !checkOut.value) return;

        const nights = Math.ceil(
            (end - start) / (1000 * 60 * 60 * 24)
        );

        const output = document.querySelector("#total_nights");

        if (output) {
            output.textContent = nights > 0
                ? nights + " Nights"
                : "Invalid Dates";
        }
    }

    if (checkIn && checkOut) {
        checkIn.addEventListener("change", calculateNights);
        checkOut.addEventListener("change", calculateNights);
    }

});
