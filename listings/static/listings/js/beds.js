function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split(";") : [];
    for (const cookie of cookies) {
        const item = cookie.trim();
        if (item.startsWith(name + "=")) return decodeURIComponent(item.slice(name.length + 1));
    }
    return "";
}

async function saveBeds(pgId) {
    const input = document.getElementById(`bed-input-${pgId}`);
    const message = document.getElementById("msg");
    const beds = Number(input.value);
    if (!Number.isInteger(beds) || beds < 0 || beds > 20) {
        message.hidden = false;
        message.className = "message error";
        message.textContent = "Beds must be a whole number between 0 and 20.";
        window.setTimeout(function () { message.hidden = true; }, 3000);
        return;
    }
    try {
        const response = await fetch(`/pgs/${pgId}/beds/`, {
            method: "POST",
            headers: {"Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken")},
            body: JSON.stringify({available_beds: beds})
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Unable to update beds.");
        document.getElementById(`beds-${pgId}`).textContent = data.available_beds;
        message.className = "message success";
        message.textContent = `Beds updated for ${data.name}.`;
    } catch (error) {
        message.className = "message error";
        message.textContent = error.message;
    }
    message.hidden = false;
    window.setTimeout(function () { message.hidden = true; }, 3000);
}

document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".save-beds").forEach(function (button) {
        button.addEventListener("click", function () {
            saveBeds(this.dataset.pgId);
        });
    });
});
