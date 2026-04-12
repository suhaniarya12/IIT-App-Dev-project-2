export function searchDoctors(ctx) {
  fetch(`http://127.0.0.1:5000/patient/search-doctors?name=${ctx.search}&department=${ctx.selectedDept}`, {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => {
    ctx.doctors = data;
  });
}

export function loadUpcoming(ctx) {
  fetch("http://127.0.0.1:5000/patient/appointments/upcoming", {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => ctx.upcoming = data);
}

export function loadHistory(ctx) {
  fetch("http://127.0.0.1:5000/patient/appointments/history", {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => ctx.history = data);
}

export function bookAppointment(ctx, d) {
  fetch("http://127.0.0.1:5000/patient/book-appointment", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Authorization": "Bearer " + localStorage.getItem("token")
    },
    body: JSON.stringify({
      doctor_id: d.doctor_id,
      date: d.selectedDate,
      time: d.selectedTime
    })
  })
  .then(res => res.json())
  .then(() => {
    alert("Booked!");
    loadUpcoming(ctx);
  });
}

export function cancelAppointment(ctx, id) {
  fetch(`http://127.0.0.1:5000/patient/cancel-appointment/${id}`, {
    method: "PUT",
    headers: {
      Authorization: "Bearer " + localStorage.getItem("token")
    }
  })
  .then(() => {
    alert("Cancelled");

    ctx.loadUpcoming();

    if (ctx.selectedDoctor && ctx.selectedDate && ctx.selectedSlot) {
      ctx.selectSlot(
        { date: ctx.selectedDate },
        ctx.selectedSlot
      );
    }

    ctx.selectedTime = "";
  });
}

export function rescheduleAppointment(ctx, a) {
  const newDate = prompt("Enter new date (YYYY-MM-DD)");
  const newTime = prompt("Enter new time (HH:MM)");

  fetch(`http://127.0.0.1:5000/patient/reschedule-appointment/${a.appointment_id}`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      "Authorization": "Bearer " + localStorage.getItem("token")
    },
    body: JSON.stringify({
      date: newDate,
      time: newTime
    })
  })
  .then(() => loadUpcoming(ctx));
}

export function updateProfile(ctx) {
  fetch("http://127.0.0.1:5000/patient/update-profile", {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      "Authorization": "Bearer " + localStorage.getItem("token")
    },
    body: JSON.stringify({
      phone: ctx.phone
    })
  })
  .then(() => alert("Profile updated"));
}

export function exportHistory() {
  fetch("http://127.0.0.1:5000/patient/export-history", {
    method: "POST",
    headers: {
      Authorization: "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => {
    alert(data.message);
  })
  .catch(() => {
    alert("Export failed");
  });
}