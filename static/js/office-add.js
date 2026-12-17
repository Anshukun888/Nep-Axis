// Phone booking form: shows the free arrival windows.

{
  const $ = (i) => document.getElementById(i),
    service = $("id_service"),
    check = watchSlots({
      url: $("add").dataset.availability,
      getService: () => service.value,
      date: $("id_date"),
      slot: $("id_slot"),
      note: $("full"),
    });
  service.addEventListener("change", check);
  addEventListener("pageshow", check);
  $("add").querySelector("[aria-invalid=true]")?.focus();
}
