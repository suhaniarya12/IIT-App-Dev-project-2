export function addDoctor(ctx) {
  fetch("http://127.0.0.1:5000/admin/add-doctor", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Authorization": "Bearer " + localStorage.getItem("token")
    },
    body: JSON.stringify({
      username: ctx.newDoctorName,
      password: ctx.newDoctorPassword,
      specialization: ctx.newDoctorSpec,
      department_id: ctx.selectedDepartment
    })
  })
  .then(async res => {
    const data = await res.json();

    if (!res.ok) {
      alert(data.message || "Failed to add doctor");
      return;
    }

    alert(data.message || "Doctor added successfully");

    ctx.newDoctorName = "";
    ctx.newDoctorPassword = "";
    ctx.newDoctorSpec = "";
    ctx.selectedDepartment = "";

    loadDoctors(ctx);
  })
  .catch(err => {
    console.error(err);
    alert("Something went wrong");
  });
}

export function loadDoctors(ctx) {
  fetch("http://127.0.0.1:5000/admin/doctors", {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => {
    ctx.allDoctors = data.map(d => ({
      ...d,
      editName: d.name,
      editSpec: d.specialization
    }));
  });
}

export function deleteDoctor(ctx, id) {
  fetch(`http://127.0.0.1:5000/admin/delete-doctor/${id}`, {
    method: "DELETE",
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(() => {
    alert("Doctor deleted");
    loadDoctors(ctx);
  });
}

export function deletePatient(ctx, id) {
  fetch(`http://127.0.0.1:5000/admin/delete-patient/${id}`, {
    method: "DELETE",
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(() => {
    alert("Patient deleted");
    ctx.searchPatients();
  });
}

export function updateDoctor(ctx, d) {
  fetch(`http://127.0.0.1:5000/admin/update-doctor/${d.id}`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      "Authorization": "Bearer " + localStorage.getItem("token")
    },
    body: JSON.stringify({
      specialization: d.editSpec
    })
  })
  .then(async res => {
    const data = await res.json();

    if (!res.ok) {
      alert(data.message || "Update failed");
      return;
    }

    alert("Doctor updated");
    loadDoctors(ctx);
  })
  .catch(() => {
    alert("Something went wrong");
  });
}

export function searchDoctorsAdmin(ctx) {
  fetch(`http://127.0.0.1:5000/admin/search-doctors?name=${ctx.searchDoctor}`, {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => {
    ctx.allDoctors = data.map(d => ({
      ...d,
      editName: d.name,
      editSpec: d.specialization
    }));
  });
}

export function searchPatients(ctx) {
  fetch(`http://127.0.0.1:5000/admin/search-patients?name=${ctx.searchPatient}`, {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => {
    ctx.patients = data;
  });
}

export function searchAppointments(ctx) {
  fetch(`http://127.0.0.1:5000/admin/search-appointments?q=${ctx.searchQuery}`, {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => {
    ctx.appointments = data;
  });
}

export function updatePatient(ctx, p) {
  fetch(`http://127.0.0.1:5000/admin/update-patient/${p.patient_id}`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      "Authorization": "Bearer " + localStorage.getItem("token")
    },
    body: JSON.stringify({
      name: p.name,
      phone: p.phone
    })
  })
  .then(() => {
    alert("Patient updated");
    ctx.searchPatients();
  });
}

export function blacklistUser(ctx, id) {
  fetch(`http://127.0.0.1:5000/admin/blacklist-user/${id}`, {
    method: "PUT",
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(() => {
    alert("User blacklisted");
    loadDoctors(ctx);
  });
}

export function toggleBlacklist(ctx, d) {
  const url = d.is_blacklisted
    ? `http://127.0.0.1:5000/admin/unblacklist-user/${d.user_id}`
    : `http://127.0.0.1:5000/admin/blacklist-user/${d.user_id}`;

  fetch(url, {
    method: "PUT",
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(() => {
    alert(d.is_blacklisted ? "User unblacklisted" : "User blacklisted");

    if (d.doctor_id || d.id) {
      loadDoctors(ctx);
    } else if (d.patient_id) {
      ctx.searchPatients();
    }
  });
}

export function loadAdminAppointments(ctx) {
  fetch("http://127.0.0.1:5000/admin/appointments", {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => {
    ctx.appointments = data;
  });
}

export function filterAppointments(ctx, type) {
  fetch(`http://127.0.0.1:5000/admin/appointments-filter?type=${type}`, {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => {
    ctx.appointments = data;
  });
}

export function loadDepartments(ctx) {
  fetch("http://127.0.0.1:5000/admin/departments", {
    headers: {
      "Authorization": "Bearer " + localStorage.getItem("token")
    }
  })
  .then(res => res.json())
  .then(data => {
    ctx.departments = data;
  });
}

export function addDepartment(ctx) {
  fetch("http://127.0.0.1:5000/admin/departments", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Authorization": "Bearer " + localStorage.getItem("token")
    },
    body: JSON.stringify({
      name: ctx.newDepartment
    })
  })
  .then(() => {
    alert("Department added");
    ctx.newDepartment = "";
    loadDepartments(ctx);
  });
}