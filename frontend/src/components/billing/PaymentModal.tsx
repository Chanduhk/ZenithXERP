import React, { useState } from 'react';
import { FormModal } from '../master-data/FormModal';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { recordPayment } from '@/api/invoices';
import { PaymentMethod } from '@/types/invoice';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { format } from 'date-fns';

interface PaymentModalProps {
  isOpen: boolean;
  onClose: () => void;
  invoiceId: string;
  invoiceNumber: string;
  balanceDue: number;
  onPaymentSuccess?: () => void;
}

export function PaymentModal({ isOpen, onClose, invoiceId, invoiceNumber, balanceDue, onPaymentSuccess }: PaymentModalProps) {
  const queryClient = useQueryClient();
  const [amount, setAmount] = useState<string>(balanceDue.toString());
  const [paymentDate, setPaymentDate] = useState<string>(format(new Date(), 'yyyy-MM-dd'));
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>(PaymentMethod.BANK_TRANSFER);
  const [referenceNumber, setReferenceNumber] = useState<string>('');
  const [remarks, setRemarks] = useState<string>('');
  
  const mutation = useMutation({
    mutationFn: () => recordPayment(invoiceId, {
      amount: parseFloat(amount),
      payment_date: paymentDate,
      payment_method: paymentMethod,
      reference_number: referenceNumber,
      remarks: remarks,
    }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['invoices'] });
      queryClient.invalidateQueries({ queryKey: ['invoice', invoiceId] });
      queryClient.invalidateQueries({ queryKey: ['invoice-payments', invoiceId] });
      onClose();
      if (onPaymentSuccess) {
        onPaymentSuccess();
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
    <FormModal isOpen={isOpen} onClose={onClose} title={`Record Payment - ${invoiceNumber}`}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="bg-amber-50 p-4 rounded-md border border-amber-200 mb-4">
          <p className="text-amber-800 font-medium">Balance Due: Rs {balanceDue.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</p>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2">
            <Label htmlFor="amount">Amount *</Label>
            <Input
              id="amount"
              type="number"
              step="0.01"
              min="0.01"
              max={balanceDue}
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              required
            />
          </div>
          
          <div className="space-y-2">
            <Label htmlFor="payment_date">Payment Date *</Label>
            <Input
              id="payment_date"
              type="date"
              value={paymentDate}
              onChange={(e) => setPaymentDate(e.target.value)}
              required
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="payment_method">Payment Method *</Label>
            <select
              id="payment_method"
              className="flex h-10 w-full rounded-md border border-slate-300 bg-white dark:bg-[#111827] px-3 py-2 text-sm text-slate-900 dark:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-600 focus-visible:ring-offset-2"
              value={paymentMethod}
              onChange={(e) => setPaymentMethod(e.target.value as PaymentMethod)}
              required
            >
              {Object.values(PaymentMethod).map(method => (
                <option key={method} value={method}>
                  {method.replace('_', ' ').toUpperCase()}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="reference_number">Reference No.</Label>
            <Input
              id="reference_number"
              type="text"
              value={referenceNumber}
              onChange={(e) => setReferenceNumber(e.target.value)}
              placeholder="Transaction ID, Cheque No, etc."
            />
          </div>
        </div>
        
        <div className="space-y-2">
          <Label htmlFor="remarks">Remarks (Optional)</Label>
          <Input
            id="remarks"
            type="text"
            value={remarks}
            onChange={(e) => setRemarks(e.target.value)}
            placeholder="Any additional notes"
          />
        </div>

        {mutation.isError && (
          <div className="text-red-500 text-sm mt-2 p-2 bg-red-50 rounded-md">
            Failed to record payment. Please check details and try again.
          </div>
        )}

        <div className="flex justify-end space-x-3 pt-4 border-t mt-6">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={mutation.isPending}>
            {mutation.isPending ? 'Saving...' : 'Record Payment'}
          </Button>
        </div>
      </form>
    </FormModal>
  );
}
