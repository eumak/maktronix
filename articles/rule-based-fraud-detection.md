---
title: How rule-based fraud detection works
description: Understand how a configurable fraud rules engine evaluates transaction facts, historical activity and risk scores with explainable, governed decisions.
slug: rule-based-fraud-detection
category: fraud-management
date: '2026-11-24'
updated: '2026-12-31'
author: Maktronix
draft: false
---

A rule-based fraud detection engine evaluates an event against configured risk conditions. In banking and payment systems, it can help an institution apply its risk policies consistently without placing all fraud decision logic inside every transaction-processing application.

The engine provides a risk evaluation, not proof that a transaction is fraudulent. The institution decides how to interpret and act on the result.

## From a transaction event to a decision

An independent screening engine receives a defined event, resolves relevant facts, evaluates the applicable published rules and returns a configured outcome.

- **Event mapping:** Translate a channel's event into the agreed screening contract
- **Fact resolution:** Obtain the current and configured historical inputs
- **Rule evaluation:** Apply the conditions relevant to the event
- **Decision policy:** Interpret results and risk scores according to the institution's policy
- **Consumer response:** The calling application determines and enforces the next action

A mobile banking application and a payment gateway may use different event structures. Mapping them to defined event types allows shared risk policies where appropriate, while retaining meaningful differences between channels.

## Facts, conditions and configurable rules

A fact is a named value available for evaluation. It can represent an attribute of the submitted transaction or a derived measure of historical activity. A condition compares a fact with a configured value or another fact.

Rules can combine conditions using AND and OR logic. Nested groups allow a risk team to express more than a single comparison. The engine needs clear types, explicit missing-value behaviour and a defined interpretation of the result. A missing or invalid value should not accidentally become a successful evaluation.

Separating rule definitions from the calling application means supported policy changes can follow a rule configuration and publication process rather than requiring a release of every consuming system. It does not remove the need for engineering when additional data or new operators are required.

Explore [configurable fraud rules](../../../sentinel/fraud-rules-engine/) for a more detailed view of the policy lifecycle.

## Why historical context matters

A transaction can look ordinary when viewed alone. Historical behaviour can provide additional context through configured measures such as event counts, aggregate amounts and the number of distinct values associated with activity.

A reliable velocity implementation depends on the definition of the event, the scope of aggregation and the quality of recorded history. Different windows, duplicate events and missing data can change results. An institution must define the intended semantics and validate them against representative data.

Avoid measuring success solely by the number of events flagged. A useful fraud control should balance detection coverage, legitimate customer friction and operational review capacity. Threshold definitions and operational configuration belong in the institution's governed environment, not public documentation.

## Risk scoring and explainable outcomes

A rule match can inform a risk score or a configured decision policy. An institution may use outcomes such as allow, challenge, review or hold, depending on its policies and available integration capabilities.

Explainability is important because teams need to understand the basis for a result, investigate unexpected behaviour and assess policy changes. Evaluation records should identify relevant rule versions, outcomes and appropriate supporting facts without unnecessarily exposing sensitive customer data.

The consuming application remains responsible for transaction execution. It must know how to interpret each supported outcome instead of assuming a screening result automatically blocks or completes a payment.

See [transaction fraud screening](../../../sentinel/transaction-screening/) and the [fraud screening API](../../../sentinel/fraud-screening-api/).

## Govern changes before publication

A risk policy should have a controlled lifecycle: prepare a draft, evaluate representative scenarios, review results, approve or amend the change, and publish an authorized version.

Simulation can help teams understand expected and exceptional cases without activating a draft rule. Compare results to agreed expectations, include legitimate activity and consider the consequences of false positives. Keep a record of who reviewed a change and which version was activated.

The [free fraud rules simulator](../../../resources/fraud-rules-simulator/) uses synthetic examples to illustrate basic evaluation. It is an educational tool, not a connection to a live banking system or a production qualification test.

## Integration and operational readiness

A technical evaluation should cover authenticated event submission, data minimization, handling of invalid payloads, duplicate requests, timeouts, response interpretation and consumer-owned fallback decisions. Test expected behaviour under realistic workload and failure conditions in an authorized test environment. Establish retention and access requirements for evaluation evidence.

No isolated simulation or throughput figure establishes production fraud prevention effectiveness. Operational readiness depends on the configured rules, the event history, integration behaviour and the institution's own validation process.

## Where Sentinel fits

[Maktronix Sentinel](../../../sentinel/) is designed for configurable transaction screening, historical facts, risk decisioning and governed rule changes. A focused evaluation can begin with a representative event type and a documented risk policy, then establish the integration and operational requirements before implementation.
