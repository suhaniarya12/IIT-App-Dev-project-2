export function register(ctx) {

  if (!ctx.username || !ctx.password || !ctx.fullName) {
    alert("Fill all required fields");
    return;
  }

  fetch("http://127.0.0.1:5000/auth/register", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      username: ctx.username,
      password: ctx.password,
      full_name: ctx.fullName,
      gender: ctx.gender,
      phone: ctx.phone,
      dob: ctx.dob
    })
  })
  .then(async res => {
    const data = await res.json();

    if (!res.ok) {
      alert(data.message || "Registration failed (try with another username)"); 
      return;
    }

    alert("Registered successfully");          
    ctx.page = "login";
  })
  .catch(err => {
    console.error(err);
    alert("Something went wrong");
  });
}