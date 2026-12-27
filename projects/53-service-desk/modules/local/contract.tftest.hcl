run "local" {
  command = plan
  assert {
    condition     = output.local_url == "http://127.0.0.1:8765/"
    error_message = "Unexpected route"
  }
}
run "reject_external" {
  command = plan
  variables { bind = "0.0.0.0" }
  expect_failures = [var.bind]
}
