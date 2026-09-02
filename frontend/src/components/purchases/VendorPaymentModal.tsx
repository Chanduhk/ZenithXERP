import React, { useState } from 'react';
import { FormModal } from '../master-data/FormModal';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { vendorBillsApi } from '@/api/vendorBills';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { format } from 'date-fns';

interface VendorPaymentModalProps {
  isOpen: boolean;
  onClose: () => void;
  billId: string;
  billNumber: string;
  balanceDue: number;
  onSuccess?: () => void;
}

export function VendorPaymentModal({ isOpen, onClose, billId, billNumber, balanceDue, onSuccess }: VendorPaymentModalProps) {
  const queryClient = useQueryClient();
  const [amount, setAmount] = useState<string>(balanceDue.toString());
  const [paymentDate, setPaymentDate] = useState<string>(format(new Date(), 'yyyy-MM-dd'));
  const [paymentMethod, setPaymentMethod] = useState<string>('bank_transfer');
  const [referenceNumber, setReferenceNumber] = useState<string>('');
  const [remarks, setRemarks] = useState<string>('');
  
  const mutation = useMutation({
    mutationFn: () => vendorBillsApi.recordPayment(billId, {
      amount: parseFloat(amount),
      payment_date: paymentDate,
      payment_method: paymentMethod,
      reference_number: referenceNumber,
      notes: remarks,
    }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['vendorBills'] });
      queryClient.invalidateQueries({ queryKey: ['vendorBill', billId] });
      queryClient.invalidateQueries({ queryKey: ['vendorBill-payments', billId] });
      onClose();
      if (onSuccess) {
        onSuccess();
      }
    }
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (parseFloat(amount) > 0) {
      mutation.mutate();
    }
  };

  return (
    <FormModal isOpen={isOpen} onClose={onClose} title={`Record Payment - ${billNumber}`}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="bg-amber-50 p-4 rounded-md border border-amber-200 mb-4">
          <p className="text-amber-800 font-medium">Balance Due: Rs {balanceDue.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</p>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2">
            <Label htmlFor="payment_date">Payment Date</Label>
            <Input
              id="payment_date"
              type="date"
              value={paymentDate}
              onChange={(e) => setPaymentDate(e.target.value)}
              required
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="amount">Amount</Label>
            <Input
              id="amount"
              type="number"
              step="0.01"
              max={balanceDue}
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              required
            />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2">
            <Label htmlFor="payment_method">Payment Method</Label>
            <select
              id="payment_method"
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
              value={paymentMethod}
              onChange={(e) => setPaymentMethod(e.target.value as any)}
            >
              <option value="cash">Cash</option>
              <option value="bank_transfer">Bank Transfer</option>
              <option value="cheque">Cheque</option>
              <option value="credit_card">Credit Card</option>
              <option value="upi">UPI</option>
              <option value="other">Other</option>
            </select>
          </div>
          <div className="space-y-2">
            <Label htmlFor="reference_number">Reference Number</Label>
            <Input
              id="reference_number"
              value={referenceNumber}
              onChange={(e) => setReferenceNumber(e.target.value)}
              placeholder="e.g. UTR or Cheque No."
            />
          </div>
        </div>

        <div className="space-y-2">
          <Label htmlFor="remarks">Remarks</Label>
          <Input
            id="remarks"
            value={remarks}
            onChange={(e) => setRemarks(e.target.value)}
            placeholder="Any internal notes"
          />
        </div>

        <div className="flex justify-end gap-3 pt-4">
          <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
          <Button type="submit" disabled={mutation.isPending || parseFloat(amount) <= 0 || parseFloat(amount) > balanceDue}>
            {mutation.isPending ? 'Recording...' : 'Record Payment'}
          </Button>
        </div>
      </form>
    </FormModal>
  );
}
