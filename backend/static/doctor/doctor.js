
export function loadDashboard(ctx) {
  fetch("http://127.0.0.1:5000/doctor/dashboard", {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => {
    ctx.appointments = data;
  });
}



export function loadAppointments(ctx) {
  fetch("http://127.0.0.1:5000/doctor/dashboard", {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => {

    ctx.appointments = data.map(a => ({
      ...a,
      newStatus: "",
      diagnosis: a.diagnosis || "",
      prescription: a.prescription || "",
      notes: a.notes || ""
    }));

  });
}




export function updateAppointment(ctx, a) {

  if (!a.newStatus) {
    alert("Select status first");
    return;
  }

  fetch(`http://127.0.0.1:5000/doctor/update-appointment/${a.appointment_id}`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      "Authorization": "Bearer " + localStorage.getItem("token")
    },
    body: JSON.stringify({
      status: a.newStatus
    })
  })
  .then(res => res.json())
  .then(() => {
    alert("Status updated");

    a.status = a.newStatus;
    a.newStatus = "";

    loadAppointments(ctx);
  });
}



export function addTreatment(ctx, a) {

  if (!a.diagnosis && !a.prescription && !a.notes) {
    alert("Enter treatment details");
    return;
  }

  fetch(`http://127.0.0.1:5000/doctor/add-treatment/${a.appointment_id}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Authorization": "Bearer " + localStorage.getItem("token")
    },
    body: JSON.stringify({
      diagnosis: a.diagnosis,
      prescription: a.prescription,
      notes: a.notes
    })
  })
  .then(res => res.json())
  .then(() => {
    alert("Treatment saved");

    a.saved = true;

  });
}



export function loadPatients(ctx) {
  fetch("http://127.0.0.1:5000/doctor/patients", {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => {
    ctx.patients = data;
  });
}



export function loadAvailability(ctx) {
  fetch("http://127.0.0.1:5000/doctor/availability", {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => {
    ctx.availabilityData = data;
  });
}

export function toggleSlot(ctx, day, slot, isAvailable) {

  fetch("http://127.0.0.1:5000/doctor/update-availability", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Authorization": "Bearer " + localStorage.getItem("token")
    },
    body: JSON.stringify({
      date: day.date,
      slot: slot,
      action: isAvailable ? "remove" : "add"
    })
  })
  .then(() => {
    loadAvailability(ctx);
  });
}