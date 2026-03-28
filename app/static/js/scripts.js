/*!
 * Start Bootstrap - SB Admin v7.0.7 (https://startbootstrap.com/template/sb-admin)
 * Copyright 2013-2023 Start Bootstrap
 * Licensed under MIT (https://github.com/StartBootstrap/startbootstrap-sb-admin/blob/master/LICENSE)
 */
//
// Scripts
//

window.addEventListener("DOMContentLoaded", (event) => {
  // Toggle the side navigation
  const sidebarToggle = document.body.querySelector("#sidebarToggle");
  if (sidebarToggle) {
    // Uncomment Below to persist sidebar toggle between refreshes
    // if (localStorage.getItem('sb|sidebar-toggle') === 'true') {
    //     document.body.classList.toggle('sb-sidenav-toggled');
    // }
    sidebarToggle.addEventListener("click", (event) => {
      event.preventDefault();
      document.body.classList.toggle("sb-sidenav-toggled");
      localStorage.setItem(
        "sb|sidebar-toggle",
        document.body.classList.contains("sb-sidenav-toggled")
      );
    });
  }

  const filterBulan = document.getElementById("filterBulan");
  const filterTahun = document.getElementById("filterTahun");
  //   const applyFilterBtn = document.getElementById("applyFilter");
  const salesDataTableBody = document.querySelector("#salesDataTable tbody");
  const rows = salesDataTableBody.querySelectorAll("tr");

  function applyTableFilter() {
    const selectedBulan = filterBulan.value;
    const selectedTahun = filterTahun.value;

    rows.forEach((row) => {
      const rowBulan = row.getAttribute("data-bulan");
      const rowTahun = row.getAttribute("data-tahun");

      const matchesBulan = selectedBulan === "" || rowBulan === selectedBulan;
      const matchesTahun = selectedTahun === "" || rowTahun === selectedTahun;

      if (matchesBulan && matchesTahun) {
        row.style.display = "";
      } else {
        row.style.display = "none";
      }
    });
  }

  //   applyFilterBtn.addEventListener("click", applyTableFilter);
  // Optional: apply filter on change for immediate feedback
  filterBulan.addEventListener("change", applyTableFilter);
  filterTahun.addEventListener("change", applyTableFilter);
});
