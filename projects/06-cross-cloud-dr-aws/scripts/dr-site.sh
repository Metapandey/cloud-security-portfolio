#!/usr/bin/env bash
# Control the application tier of the AWS DR site.
#
# Usage:
#   ./dr-site.sh status   <asg-name> <target-group-arn>
#   ./dr-site.sh up       <asg-name> <instance-count>
#   ./dr-site.sh down     <asg-name>
#
# Run with an identity that can change the auto scaling group. Nothing here touches DNS or
# the database. Those steps are in the runbooks because each needs a human decision.
set -euo pipefail

usage() {
  sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'
  exit 1
}

cmd="${1:-}"
[ -n "$cmd" ] || usage

case "$cmd" in
  status)
    [ "$#" -eq 3 ] || usage
    asg="$2"
    tg="$3"
    echo "Auto scaling group:"
    aws autoscaling describe-auto-scaling-groups \
      --auto-scaling-group-names "$asg" \
      --query 'AutoScalingGroups[0].{Desired:DesiredCapacity,Min:MinSize,Max:MaxSize,Running:length(Instances)}' \
      --output table
    echo "Target health:"
    aws elbv2 describe-target-health \
      --target-group-arn "$tg" \
      --query 'TargetHealthDescriptions[].{Target:Target.Id,State:TargetHealth.State}' \
      --output table
    ;;

  up)
    [ "$#" -eq 3 ] || usage
    asg="$2"
    count="$3"
    case "$count" in
      ''|*[!0-9]*) echo "instance-count must be a whole number" >&2; exit 1 ;;
    esac
    echo "Scaling ${asg} to ${count} instances"
    aws autoscaling set-desired-capacity \
      --auto-scaling-group-name "$asg" \
      --desired-capacity "$count" \
      --honor-cooldown
    echo "Done. Check progress with: $0 status <asg-name> <target-group-arn>"
    ;;

  down)
    [ "$#" -eq 2 ] || usage
    asg="$2"
    echo "Scaling ${asg} to 0 instances"
    aws autoscaling set-desired-capacity \
      --auto-scaling-group-name "$asg" \
      --desired-capacity 0
    ;;

  *)
    usage
    ;;
esac
